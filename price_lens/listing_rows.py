"""Paint only visible shop sightings; a 100-row response creates no row widgets."""
from bisect import bisect_right
from dataclasses import dataclass,field
import re
from PySide6.QtCore import Signal,QPointF,QPoint,QRect,QRectF,Qt,QVariantAnimation,QEasingCurve
from PySide6.QtGui import QPen,QColor,QFont,QFontMetrics,QPainter
from PySide6.QtWidgets import QWidget,QSizePolicy

from .domain import age_text
from .gui_currency import paint_icon
from .ui_components import mesos
from .motion import enabled
from .number_motion import NumberRoll
from .slide_surface import invalidate_surface
from .shop_panel import ShopPanel


@dataclass
class ListingRow:
    listing:object
    per_set:bool=False
    quantity:str=field(init=False)
    age:str=''
    roll:NumberRoll=field(default_factory=NumberRoll,repr=False)

    def __post_init__(self):
        item = self.listing
        parts = ['per set' if self.per_set else 'each']
        if item.quantity > 1 and not self.per_set:
            parts.append(f'in {item.quantity:,}s')
        if item.stock is not None:
            parts.append(f'{item.stock:,} in stock')
        copies = getattr(item, 'copies', 1)
        if copies > 1:
            parts.append(f'{copies:,}×' + (' grouped' if item.near else ''))
        if getattr(item, 'manual', False):
            parts.append('Manual')
        warning = {'gone': 'Gone', 'likely': 'Likely sold', 'reported': 'May be gone'}.get(
            getattr(item, 'status', ''))
        if warning:
            parts.append(warning)
        self.quantity = ' · '.join(parts)

    def formatted_age(self, now):
        seconds = max(0, now - self.listing.last_seen)
        when = 'now' if seconds < 60 else age_text(seconds) + ' ago'
        if getattr(self.listing, 'approximate', False):
            when = 'about ' + when
        return f'{self.quantity} · seen {when}'

    def update_age(self,now):
        self.age=self.formatted_age(now)
        self.roll.set_text(self.age,False)


class ListingRows(QWidget):
    selected = Signal(object)
    expanded = Signal(int)

    def __init__(self,parent=None):
        super().__init__(parent);self.rows=[];self.boxes=[];self.starts=[];self.alpha=1.0;self.lift=0.0;self.last_painted_count=0
        self.revealing=False;self.pending_reveal=False
        self.row_motion={}
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.setMouseTracking(True)
        self.animation=QVariantAnimation(self);self.animation.setDuration(130)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic);self.animation.valueChanged.connect(self.advance)
        self.animation.finished.connect(self.finish_reveal)
        self.rolling=set();self.fading=set();self.age_alpha=1.0
        self.digits=QVariantAnimation(self);self.digits.setDuration(160)
        self.digits.setEasingCurve(QEasingCurve.Type.OutCubic);self.digits.valueChanged.connect(self.advance_ages)
        self.fade=QVariantAnimation(self);self.fade.setDuration(110)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic);self.fade.valueChanged.connect(self.fade_ages)
        self.setFixedHeight(0)

        self.detail = self.detail_clip = self.selection = self.pressed = self.hovered = None
        self.detail_index = -1
        self.reveal = QVariantAnimation(self)
        self.reveal.setDuration(185)
        self.reveal.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.reveal.valueChanged.connect(self._resize_detail)
        self.reveal.finished.connect(self._settled)
        self.gap = 0
        self.target_gap = self.base_height = 0
        self.follow_selection = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Shop listings')

    def _resize_detail(self, height):
        self.gap = round(height)
        if self.detail_clip:
            if self.gap and 0 <= self.detail_index < len(self.rows):
                y = self.starts[self.detail_index] + self.boxes[self.detail_index][0].height() + 3
                self.detail_clip.setGeometry(0, y, self.width(), max(0, self.gap-4))
                self.detail_clip.show()
            else:
                self.detail_clip.hide()
        self.setFixedHeight(self.base_height + self.gap)
        self.redraw()

    def _settled(self):
        if self.follow_selection and self.selection is not None and self.detail_index >= 0:
            self.follow_selection = False
            self.expanded.emit(self.starts[self.detail_index])

    def _animate_detail(self, height):
        if height == self.target_gap and (self.reveal.state() == self.reveal.State.Running or height == self.gap):
            return
        self.reveal.stop()
        self.target_gap = height
        if enabled(self) and height != self.gap:
            self.reveal.setStartValue(float(self.gap))
            self.reveal.setEndValue(float(height))
            self.reveal.start()
        else:
            self._resize_detail(height)
            self._settled()

    def present(self, report, now):
        if self.selection is None:
            return
        if not self.detail:
            self.detail_clip = QWidget(self)
            self.detail_clip.hide()
            self.detail = ShopPanel(self.detail_clip)
            self.detail.show()
        self.detail.present(self.selection, report, now)
        self._fit_detail()

    def fit_available(self, height):
        limit = max(86,min(216,height-108))
        if getattr(self,'map_limit',None)!=limit:
            self.map_limit=limit
            if self.selection and self.detail and self.detail.map.pin:
                self._fit_detail()

    def _fit_detail(self):
        width = self.width()
        if self.detail.map.pin:
            picture = self.detail.map.pin[0]
            self.detail.map.setFixedHeight(max(86,min(getattr(self,"map_limit",216),round((width-14)*picture.height()/picture.width())+6)))
        self.detail.layout().activate()
        height = max(self.detail.heightForWidth(width), self.detail.sizeHint().height())
        self.detail.setGeometry(0, 0, width, height)
        self._animate_detail(height+4)

    def collapse(self, *, instant=False):
        if self.detail:
            self.detail.indicator.motion.reset()
            self.detail.listing=self.detail.report=None
        if self.selection is not None:
            self.selection = None
            self.selected.emit(None)
        if instant:
            self.reveal.stop()
            self.target_gap = 0
            self.detail_index = -1
            if self.gap:
                self._resize_detail(0)
        else:
            self._animate_detail(0)

    def toggle(self, index):
        listing = self.rows[index].listing
        if index == self.detail_index and self.selection is not None:
            self.collapse()
            return
        self.collapse(instant=True)
        self.detail_index = index
        self.follow_selection = True
        self.selection = listing
        self.selected.emit(listing)

    def offset(self, index):
        return self.gap if index > self.detail_index else 0

    def hit(self, pos):
        # During steady scrolling only the two possible intervals around
        # the expansion need testing. Moving rows can cross these intervals.
        indexes = set(self.row_motion)
        for y in (pos.y()-self.lift, pos.y()-self.lift-self.gap):
            i = bisect_right(self.starts, y)-1
            if i >= 0:
                indexes.add(i)
        for index in sorted(indexes, reverse=True):
            lift, alpha = self.row_visual(index)
            box = self.boxes[index][0]
            if alpha > 0 and QRectF(box).translated(0, lift+self.offset(index)).contains(pos):
                return index
        return None

    def mousePressEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.pressed = self.hit(event.position())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton:
            pressed, self.pressed = self.pressed, None
            if pressed is not None and pressed == self.hit(event.position()):
                self.toggle(pressed)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.selection is not None:
            self.collapse()
            return
        super().keyPressEvent(event)

    def fonts(self):
        regular=QFont(self.font());regular.setPixelSize(10)
        bold=QFont(regular);bold.setWeight(QFont.Weight.DemiBold)
        price=QFont(bold);price.setPixelSize(12)
        return regular,bold,price

    def set_rows(self,rows):
        def keys(values):
            counts={};result=[]
            for row in values:
                listing=row.listing
                offer=(listing.seller,listing.location,getattr(listing,'channel',None),
                       getattr(listing,'room',None),listing.price,listing.quantity,row.per_set)
                occurrence=counts.get(offer,0);counts[offer]=occurrence+1
                result.append((offer,occurrence))
            return result
        def same_content(a,b):
            return a.listing == b.listing
        old_keys,new_keys=keys(self.rows),keys(rows)
        unchanged=old_keys==new_keys and all(same_content(a,b) for a,b in zip(self.rows,rows))
        if unchanged:
            rows[:]=self.rows;self.rows=rows
            return
        self.pressed = self.hovered = None
        if self.selection is not None:
            # Rebind only the exact same sighting after a partial list completes.
            try:
                self.detail_index = next(i for i,r in enumerate(rows) if r.listing == self.selection)
            except StopIteration:
                self.collapse(instant=True)
        elif self.gap:
            self.collapse(instant=True)
        before={key:(row,self.starts[index]+self.row_visual(index)[0],self.row_visual(index)[1])
                for index,(key,row) in enumerate(zip(old_keys,self.rows))}
        entering=bool(rows) and not self.rows
        self.animation.stop();self.finish_ages();self.finish_reveal()
        for index,key in enumerate(new_keys):
            previous=before.get(key)
            if previous is not None and same_content(previous[0],rows[index]):rows[index]=previous[0]
        self.rows=rows;self.reflow()
        if enabled(self) and rows:
            if entering:self.start_reveal()
            else:
                for index,key in enumerate(new_keys):
                    previous=before.get(key)
                    if previous is None:motion=(8.,0.,220)
                    else:
                        old,top,alpha=previous
                        dy=top-self.starts[index]
                        changed=not same_content(old,rows[index])
                        if changed and alpha==1:alpha=.55
                        if abs(dy)<.01 and alpha==1:continue
                        motion=(dy,alpha,130 if changed else 220)
                    self.row_motion[index]=motion
                if self.row_motion:
                    self.animation.setDuration(220 if any(dy or duration==220 for dy,_,duration in self.row_motion.values()) else 130)
                    self.animation.setStartValue(0.);self.animation.setEndValue(1.);self.advance(0.)
                    self.animation.start()
        else:self.pending_reveal=entering and not self.isVisible()

    def start_reveal(self):
        self.pending_reveal=False;self.revealing=True
        self.animation.setDuration(220)
        self.advance(0.0)
        self.animation.setStartValue(self.alpha);self.animation.setEndValue(1.0);self.animation.start()

    def finish_reveal(self):
        self.animation.stop();self.revealing=False;self.pending_reveal=False
        self.row_motion.clear()
        self.alpha=1.0;self.lift=0.0;self.redraw()

    def row_visual(self,index):
        motion=self.row_motion.get(index)
        if motion is None:return (self.lift,self.alpha) if self.revealing else (0.,1.)
        dy,alpha,duration=motion
        elapsed=min(1.,self.animation.currentTime()/duration)
        fade=1-(1-elapsed)**3
        return dy*(1-self.alpha),alpha+(1-alpha)*fade

    def refresh_ages(self,now):
        updates=[(index,row.age) for index,row in enumerate(self.rows) if row.age!=row.formatted_age(now)]
        if not updates:return
        self.finish_ages();visible=self.rect();parent=self.parentWidget();active=enabled(self)
        while parent is not None:
            visible=visible.intersected(QRect(self.mapFrom(parent,QPoint()),parent.size()));parent=parent.parentWidget()
        shape=lambda value:re.sub(r'\d+(?:[,.]\d+)*','#',value)
        metrics=QFontMetrics(self.fonts()[0])
        for index,before in updates:
            row=self.rows[index];row.update_age(now)
            if not active or not self.boxes[index][0].intersects(visible):continue
            if shape(before)==shape(row.age) and metrics.horizontalAdvance(row.age)<=self.width()-14:
                row.roll.set_text(before,False);row.roll.set_text(row.age,True);self.rolling.add(index)
            else:self.fading.add(index)
        self.reflow();self.redraw()
        if self.rolling:self.digits.setStartValue(0.0);self.digits.setEndValue(1.0);self.digits.start()
        if self.fading:self.fade.setStartValue(.55);self.fade.setEndValue(1.0);self.fade.start()

    def advance_ages(self,value):
        for index in self.rolling:self.rows[index].roll.progress=float(value)
        self.redraw()

    def fade_ages(self,value):self.age_alpha=float(value);self.redraw()

    def finish_ages(self):
        self.digits.stop();self.fade.stop()
        for index in self.rolling:self.rows[index].roll.finish()
        self.rolling.clear();self.fading.clear();self.age_alpha=1.0

    def reflow(self):
        regular,_,price=self.fonts();metrics=QFontMetrics(regular);price=QFontMetrics(price);top=0;self.boxes=[];self.starts=[]
        width=max(80,self.width()-14);head=price.height()
        flags=int(Qt.TextFlag.TextWordWrap)
        for row in self.rows:
            # Use a shared top line when seller, position and price all fit.
            place_width=metrics.horizontalAdvance(row.listing.place)
            amount=getattr(row.listing,'printed_each','') or mesos(row.listing.price)
            compact=(width>=300 and place_width+price.horizontalAdvance(amount)+165<=width)
            place=0 if compact else max(metrics.height(),metrics.boundingRect(QRect(0,0,width-15,1000),flags,row.listing.place).height())
            age=max(metrics.height(),metrics.boundingRect(QRect(0,0,width,1000),flags,row.age).height())
            height=14+head+place+age+(6 if place else 3)
            self.starts.append(top);self.boxes.append((QRect(0,top,self.width(),height),head,place,age));top+=height+5
        self.base_height = max(0,top-5)
        if self.selection and self.detail:
            self._fit_detail()
        self._resize_detail(self.gap)

    def advance(self,value):
        if not enabled(self):self.finish_reveal();return
        self.alpha=float(value);self.lift=8*(1-self.alpha) if self.revealing else 0.0;self.redraw()

    def redraw(self):invalidate_surface(self);self.update()

    def paintEvent(self,event):
        if self.alpha<1 and not enabled(self):self.finish_reveal()
        painter=QPainter(self)
        regular,bold,price=self.fonts();seller_metrics=QFontMetrics(bold);price_metrics=QFontMetrics(price);self.last_painted_count=0
        top=event.rect().top()-self.lift;bottom=event.rect().bottom()-self.lift
        first=max(0,bisect_right(self.starts,top-self.gap)-1);visible=set(self.row_motion)
        for index in range(first,len(self.rows)):
            if self.starts[index]+self.offset(index)>bottom:break
            visible.add(index)
        for index in sorted(visible):
            box,head,place_h,age_h=self.boxes[index]
            lift,alpha=self.row_visual(index);lift+=self.offset(index);drawn=QRectF(box).translated(0,lift)
            if drawn.top()>event.rect().bottom() or drawn.bottom()<event.rect().top() or alpha<=0:continue
            painter.save();painter.setOpacity(alpha);painter.translate(0.,lift)
            self.last_painted_count+=1;row=self.rows[index]
            active = index == self.detail_index and self.selection is not None
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor('#404253' if active else '#31435a' if self.hovered == index else '#263345'))
            painter.drawRoundedRect(QRectF(box),6,6)
            amount=getattr(row.listing,'printed_each','') or mesos(row.listing.price)
            price_width=price_metrics.horizontalAdvance(amount)+21
            left=box.adjusted(7,7,-7,-7);painter.setFont(bold);painter.setPen(QColor('#e4eaf3'))
            seller_width=max(20,left.width()-price_width-7)
            if not place_h:
                place_width=QFontMetrics(regular).horizontalAdvance(row.listing.place)
                px=min(left.center().x()-place_width//2,left.right()-price_width-place_width-25)
                seller_width=px-left.x()-8
                painter.setFont(regular)
                painter.drawText(QRect(px,left.y(),place_width+2,head),Qt.AlignmentFlag.AlignVCenter,row.listing.place)
                painter.setFont(bold)
            seller=seller_metrics.elidedText(row.listing.seller,Qt.TextElideMode.ElideRight,seller_width)
            painter.drawText(QRect(left.x(),left.y(),seller_width,head),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,seller)
            painter.setFont(price);painter.setPen(QColor('#efd09a'))
            painter.drawText(QRect(left.right()-price_width,left.y(),price_width-19,head),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,amount)
            paint_icon(painter,QRectF(left.right()-15,left.y()+(head-14)/2,16,14))
            painter.setFont(regular);painter.setPen(QColor('#e4eaf3'))
            y=left.y()+head+3
            painter.setPen(QPen(QColor('#eac67e' if active else '#9eb3c9'), 1.3))
            x,cy=(left.right()-6,y+place_h/2) if place_h else (px+place_width+10,left.y()+head/2)
            dy = -2 if active else 2
            painter.drawLine(QPointF(x-4,cy-dy),QPointF(x,cy+dy))
            painter.drawLine(QPointF(x,cy+dy),QPointF(x+4,cy-dy))
            painter.setPen(QColor('#e4eaf3'))
            if place_h:painter.drawText(QRect(left.x(),y,left.width()-15,place_h),int(Qt.TextFlag.TextWordWrap),row.listing.place)
            painter.setPen(QColor('#a7b7cd'))
            age_box=QRect(left.x(),y+(place_h+3 if place_h else 0),left.width(),age_h)
            if index in self.rolling:row.roll.paint(painter,age_box,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
            else:
                painter.save()
                if index in self.fading:painter.setOpacity(alpha*self.age_alpha)
                painter.drawText(age_box,int(Qt.TextFlag.TextWordWrap),row.age);painter.restore()
            painter.restore()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if event.oldSize().width()!=event.size().width():self.reflow()

    def mouseMoveEvent(self,event):
        index = self.hit(event.position())
        listing = self.rows[index].listing if index is not None else None
        if index != self.hovered:
            self.hovered = index
            self.redraw()
        self.setCursor(Qt.CursorShape.PointingHandCursor if listing else Qt.CursorShape.ArrowCursor)
        self.setToolTip(listing.location if listing else '')
        super().mouseMoveEvent(event)

    def leaveEvent(self,event):
        self.hovered = self.pressed = None
        self.redraw()
        super().leaveEvent(event)

    def showEvent(self,event):
        super().showEvent(event)
        if self.pending_reveal:
            if enabled(self):self.start_reveal()
            else:self.finish_reveal()

    def hideEvent(self,event):
        self.pressed = self.hovered = None
        if self.reveal.state()==self.reveal.State.Running:
            self.reveal.stop()
            self._resize_detail(self.target_gap)
        self.finish_reveal();self.finish_ages();super().hideEvent(event)
