"""Bounded session-only sightings; no frames, disk history or market requests."""
from collections import OrderedDict
from copy import deepcopy
import math
import time
from PySide6.QtCore import QCoreApplication,QEvent,Qt,QSize,QRectF,QRect,QPoint,QObject,QTimer,Signal,QVariantAnimation,QEasingCurve
from PySide6.QtGui import QColor,QFont,QPixmap,QPainter,QRegion
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QPushButton,QStyledItemDelegate,QStyle,QStyleOptionViewItem,QToolTip
from .motion import MotionLabel,enabled
from .domain import age_text,asking_price,compare
from .gui_currency import paint_icon,visual_text
from . import price_row as style_row
from .number_motion import NumberRoll
from .item_identity import observed_item
from .slide_surface import invalidate_surface
from .thumbnails import ThumbnailReveals, art_icon, placeholder_icon


class ActiveCards(QObject):
    """GUI-only retention; never supplies screen labels or verified offers."""
    changed=Signal()
    grace=2.0

    def __init__(self,parent=None):
        super().__init__(parent);self.groups={True:(),False:()};self.deadlines={};self.due=None
        self.context=None;self.page=None
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.changed.emit)

    @staticmethod
    def slot(row,index):
        slot=row.get('shop_slot')
        return (row.get('shop_page'),tuple(slot)) if slot is not None else ('row',index,row.get('name'),row.get('tier'))

    def discard(self,hovered):
        self.groups[hovered]=()
        for key in list(self.deadlines):
            if key[0]==hovered:self.deadlines.pop(key)

    def distinct_offers(self, cards, item_for):
        """Group verified shop asks only in the panel, after per-slot retention."""
        if len(cards) < 2:
            return cards
        offers = {}
        distinct = []
        for index, (row, hovered) in enumerate(cards):
            price = row.get('price')
            item = item_for(row) if price and not hovered else None
            unit = asking_price(item, price.get('quantity'), price.get('mesos')) if item else None
            if unit is not None:
                key = (item.game_id, unit)
                held = (row.get('_offer_context') == 'last_seen'
                        or (False, self.slot(row, index)) in self.deadlines)
                if key in offers:
                    position, previous_held = offers[key]
                    if previous_held and not held:
                        distinct[position] = (row, hovered)
                        offers[key] = (position, False)
                    continue
                offers[key] = (len(distinct), held)
            distinct.append((row, hovered))
        return distinct

    def observe(self,rows,tooltip,*,retain=True,now=None,context=None,page=None,identity=None):
        now=time.monotonic() if now is None else now
        incoming={True:(tooltip,) if tooltip else (),False:tuple(rows)}
        if self.context is not None and context!=self.context:
            self.discard(True);self.discard(False)
        if self.page is not None and page!=self.page:self.discard(False)
        self.context=context;self.page=page
        identify=identity or (lambda row:(row['name'],row.get('tier')) if row.get('name') else None)

        def signatures(group):
            result=set()
            for row in group:
                item=identify(row)
                if item:
                    slot=row.get('shop_slot')
                    result.add((item,row.get('shop_page'),tuple(slot) if slot is not None else None))
            return result

        # A retained listing that returns on the same page is already on
        # screen. Only a new display identity can replace the other group.
        for hovered,current in incoming.items():
            other=not hovered
            if not current or incoming[other] or not self.groups[other]:
                continue
            if signatures(current)-signatures(self.groups[hovered]):
                self.discard(other)
        for hovered,current in incoming.items():
            previous=self.groups[hovered]
            if current and hovered:self.discard(hovered)
            verified_slots=bool(current and not hovered and all(row.get('shop_slot') is not None for row in (*previous,*current))
                                and len({row.get('shop_page') for row in (*previous,*current)})==1)
            if current and not hovered and not verified_slots:self.discard(hovered);previous=()
            if verified_slots and retain:
                saved={self.slot(row,index):row for index,row in enumerate(previous)}
                usable=[]
                for index,row in enumerate(current):
                    slot=self.slot(row,index);old=saved.get(slot);key=(hovered,slot)
                    if old and identify(old) and not identify(row):
                        deadline=self.deadlines.setdefault(key,now+self.grace)
                        if now<deadline:continue
                    usable.append(row)
                current=tuple(usable)
            keyed={(hovered,True if hovered else self.slot(row,index)) for index,row in enumerate(current)}
            result=list(deepcopy(current))
            for key in keyed:self.deadlines.pop(key,None)
            if retain:
                for index,row in enumerate(previous):
                    key=(hovered,True if hovered else self.slot(row,index))
                    if key in keyed or hovered and current:continue
                    deadline=self.deadlines.setdefault(key,now+self.grace)
                    if now<deadline:result.append(row)
                    else:self.deadlines.pop(key,None)
            else:self.discard(hovered)
            self.groups[hovered]=tuple(sorted(result,key=lambda row:(row.get('area') or {}).get('y',0)) if verified_slots else result)
        due=min(self.deadlines.values(),default=None)
        if due!=self.due or due is not None and not self.timer.isActive():
            self.timer.stop();self.due=due
            if due is not None:self.timer.start(max(1,math.ceil((due-now)*1000)))
        return [(row,hovered) for hovered in (True,False) for row in self.groups[hovered]]


class RecentRows(QListWidget):
    """Paint only nearby rows, at their interpolated positions while moving."""
    row_height=style_row.HEIGHT+style_row.GAP

    def __init__(self,parent=None):
        super().__init__(parent);self.motion={};self.progress=1.0;self.hovered=None;self.pressed=None;self.pixels={}
        self.star_hover=None
        self.model().dataChanged.connect(self.invalidate_data)
        self.artwork=ThumbnailReveals(self)

    def invalidate_data(self,first,last,*_):
        for row in range(first.row(),last.row()+1):self.pixels.pop(self.identity(self.item(row)),None)

    @staticmethod
    def identity(item):
        row=item.data(Qt.ItemDataRole.UserRole) if item else None
        return row['item'].game_id if row else None

    def target_rect(self,item):return super().visualItemRect(item)

    def visualItemRect(self,item):
        rect=self.target_rect(item);motion=self.motion.get(self.identity(item))
        if motion:rect.translate(0,round(motion[0]*(1-self.progress)))
        return rect

    def opacity(self,item):
        motion=self.motion.get(self.identity(item))
        return 1.0 if not motion else motion[1]+(1-motion[1])*self.progress

    def wheelEvent(self,event):
        # Route both mouse wheels and touchpads through the same easing
        # controller as the live rows above. No history scroll offset.
        if self.owner.page:
            QCoreApplication.sendEvent(self.owner.page.viewport(),event)
        else:
            event.ignore()

    def page_rect(self):
        page=self.owner.page
        if page is None:
            return self.viewport().rect()
        view=page.viewport()
        return QRect(self.viewport().mapFrom(view,QPoint()),view.size())

    def nearby(self):
        page=self.page_rect()
        start=max(0,page.top()//self.row_height-1)
        stop=min(self.count(),max(0,page.bottom()//self.row_height+3))
        items={self.identity(self.item(i)):self.item(i) for i in range(start,stop)}
        if self.motion:
            for identity in self.motion:
                item=self.owner.rows_by_id.get(identity)
                if item is not None:items[identity]=item
        return items.values()

    def itemAt(self,point,y=None):
        if y is not None:point=QPoint(point,y)
        return next((item for item in reversed(list(self.nearby())) if self.visualItemRect(item).contains(point) and self.opacity(item)>.1),None)

    def paintEvent(self,event):
        painter=QPainter(self.viewport());painter.setClipRegion(event.region())
        nearby=list(self.nearby());identities={self.identity(item) for item in nearby}
        # Height changes in the active-card canvas can expose the whole history
        # viewport. Reuse each unchanged row's pixels rather than repainting its
        # text, thumbnail and price whenever a different item appears above it.
        # Keep only viewport neighbors, not one pixmap per session entry.
        self.pixels={identity:cached for identity,cached in self.pixels.items() if identity in identities}
        for item in nearby:
            rect=self.visualItemRect(item)
            if not rect.intersects(event.rect()):continue
            option=QStyleOptionViewItem();self.initViewItemOption(option);option.rect=rect;option.state&=~QStyle.StateFlag.State_MouseOver
            identity=self.identity(item)
            if identity==self.hovered:option.state|=QStyle.StateFlag.State_MouseOver
            dpr=self.viewport().devicePixelRatioF()
            signature=(rect.size(),dpr,option.font.toString(),option.palette.cacheKey(),option.state)
            cached=self.pixels.get(identity)
            if cached is None or cached[0]!=signature:
                pixels=QPixmap(max(1,round(rect.width()*dpr)),max(1,round(rect.height()*dpr)));pixels.setDevicePixelRatio(dpr);pixels.fill(Qt.GlobalColor.transparent)
                row_painter=QPainter(pixels);option.rect=QRect(QPoint(),rect.size())
                self.itemDelegate().paint(row_painter,option,self.indexFromItem(item));row_painter.end()
                self.pixels[identity]=(signature,pixels)
            else:pixels=cached[1]
            painter.save();painter.setOpacity(self.opacity(item));painter.drawPixmap(rect.topLeft(),pixels)
            icon=item.icon()
            if icon.isNull():icon=placeholder_icon(style_row.ART,dpr)
            icon.paint(painter,style_row.image_rect(rect).adjusted(5,5,-5,-5))
            painter.restore()

    def target(self,point):
        item=self.itemAt(point)
        if not item:return None,False
        bounds=self.visualItemRect(item)
        if point.y()>=bounds.y()+style_row.HEIGHT:return None,False
        return self.identity(item),bool(self.owner.watchlist and style_row.star_rect(bounds).contains(point))

    def viewportEvent(self,event):
        if event.type()==QEvent.Type.ToolTip:
            identity,star=self.target(event.pos())
            if star:
                text='Stop watching this item' if identity in self.owner.watchlist.ids else 'Watch this item'
                QToolTip.showText(event.globalPos(),text,self.viewport())
                return True
        return super().viewportEvent(event)

    def mouseMoveEvent(self,event):
        identity,star=self.target(event.position().toPoint())
        star_id=identity if star else None
        if (identity,star_id)!=(self.hovered,self.star_hover):
            previous=self.hovered
            self.hovered,self.star_hover=identity,star_id
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if identity else Qt.CursorShape.ArrowCursor)
            self.owner.update_rows({previous,identity})
        super().mouseMoveEvent(event)

    def leaveEvent(self,event):
        previous=self.hovered
        self.hovered=self.star_hover=None
        self.owner.update_rows({previous})
        super().leaveEvent(event)

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.pressed=self.target(event.position().toPoint())

    def mouseReleaseEvent(self,event):
        pressed,self.pressed=self.pressed,None
        if event.button()!=Qt.MouseButton.LeftButton:return
        identity,star=self.target(event.position().toPoint())
        if not identity or pressed!=(identity,star):return
        item=self.owner.rows_by_id.get(identity)
        if not item:return
        if star:
            self.owner.watchlist.toggle(item.data(Qt.ItemDataRole.UserRole)['item'])
        else:
            self.itemClicked.emit(item)


class RecentDelegate(QStyledItemDelegate):
    def paint(self,painter,option,index):
        row=index.data(Qt.ItemDataRole.UserRole)
        host=self.parent()
        rect=option.rect
        item=row['item']
        hovered=bool(option.state&QStyle.StateFlag.State_MouseOver)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor('#54657b' if hovered else '#303b4b'))
        painter.setBrush(QColor('#253143' if hovered else '#202734'))
        painter.drawRoundedRect(QRectF(rect.x()+.5,rect.y()+.5,rect.width()-1,style_row.HEIGHT-1),9,9)
        image=style_row.image_rect(rect)
        painter.setPen(QColor('#3c4b5f'));painter.setBrush(QColor('#222c3b'))
        painter.drawRoundedRect(QRectF(image).adjusted(1,1,-1,-1),5,5)
        star=style_row.star_rect(rect)
        left=image.x()+image.width()+style_row.SPACE
        right=star.x()-style_row.SPACE
        value=index.data(Qt.ItemDataRole.UserRole+1)
        width=style_row.price_width(value)
        font=QFont(option.font)
        font.setPixelSize(style_row.NAME_PX);font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font);painter.setPen(QColor(style_row.NAME))
        align=Qt.AlignmentFlag.AlignVCenter
        name_width=max(1,right-width-6-left)
        name=painter.fontMetrics().elidedText(item.name,Qt.TextElideMode.ElideRight,name_width)
        painter.drawText(QRect(left,rect.y()+10,name_width,23),align|Qt.AlignmentFlag.AlignLeft,name)
        font.setPixelSize(style_row.price_size(value));painter.setFont(font)
        painter.setPen(QColor(style_row.GOLD if index.data(Qt.ItemDataRole.UserRole+2) else style_row.MUTED))
        roll=host.rolls.get(item.game_id)
        if roll:roll.paint(painter,QRect(right-width,rect.y()+10,width,23),align|Qt.AlignmentFlag.AlignRight,paint_icon)

        font.setPixelSize(style_row.CAPTION_PX);font.setWeight(QFont.Weight.Normal);painter.setFont(font)
        painter.setPen(QColor(style_row.MUTED))
        age=age_text(max(0,time.time()-row['seen']))+' ago'
        age_width=painter.fontMetrics().horizontalAdvance(age)+4
        painter.drawText(QRect(right-age_width,rect.y()+34,age_width,16),align|Qt.AlignmentFlag.AlignRight,age)
        price=row.get('price') or {}
        listed=compare(item,price.get('quantity'),price.get('mesos'),None).unit_price
        caption='No shop price' if listed is None else 'Last seen price'+('/set' if item.per_set else '')
        caption_width=painter.fontMetrics().horizontalAdvance(caption)+1
        painter.drawText(QRect(left,rect.y()+34,caption_width,16),align|Qt.AlignmentFlag.AlignLeft,caption)
        if listed is not None:
            font.setPixelSize(12);painter.setFont(font);painter.setPen(QColor(style_row.NAME))
            x=left+caption_width+4
            amount=NumberRoll(visual_text(style_row.price_text(listed)))
            amount.paint(painter,QRect(x,rect.y()+34,max(1,right-age_width-6-x),16),align|Qt.AlignmentFlag.AlignLeft,paint_icon)
        watches=host.owner.watchlist
        if watches:
            watched=item.game_id in watches.ids
            if watched or host.star_hover==item.game_id:
                painter.setBrush(QColor('#403525' if watched else '#303c4e'))
                painter.setPen(QColor('#c8a363' if watched else '#53647b'))
                painter.drawRoundedRect(QRectF(star).adjusted(.5,.5,-.5,-.5),6,6)
            font.setPixelSize(20);font.setWeight(QFont.Weight.Medium);painter.setFont(font)
            painter.setPen(QColor('#f5d798' if watched else '#b5c1d2'))
            painter.drawText(star,Qt.AlignmentFlag.AlignCenter,'★' if watched else '☆')
        painter.restore()


class RecentItems(QWidget):
    chosen=Signal(object)
    changed=Signal()

    def __init__(self,parent=None,limit=100,*,watchlist=None):
        super().__init__(parent);self.limit=limit;self.entries=OrderedDict();self.active=set();self.fingerprint=None;self.rows_by_id={};self.rolls={}
        self.watchlist=watchlist
        self.watch_ids=watchlist.ids if watchlist else frozenset()
        if watchlist:watchlist.changed.connect(self.refresh_watches)
        self.content=QWidget(self)
        layout=QVBoxLayout(self.content);layout.setContentsMargins(0,10,0,0);layout.setSpacing(7)
        header=QHBoxLayout();self.caption=MotionLabel('Recent items');self.caption.setStyleSheet(style_row.HEADING)
        header.addWidget(self.caption,1);self.clear_button=QPushButton('Clear');self.clear_button.setObjectName('quiet');self.clear_button.clicked.connect(self.clear);header.addWidget(self.clear_button);layout.addLayout(header)
        self.page=None
        self.anchor=None
        self.adjusting=False
        self.reflow=QTimer(self)
        self.reflow.setSingleShot(True)
        self.reflow.timeout.connect(self.sync_page)
        self.rows=RecentRows(self);self.rows.owner=self;self.rows.rolls=self.rolls;self.rows.setItemDelegate(RecentDelegate(self.rows));self.rows.setMouseTracking(True)
        self.rows.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);self.rows.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.rows.setStyleSheet('QListWidget{border:0;background:transparent;}');layout.addWidget(self.rows)
        self.rows.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rows.itemClicked.connect(lambda item:self.chosen.emit(item.data(Qt.ItemDataRole.UserRole)['item']))
        self.animating=set()
        self.animation=QVariantAnimation(self);self.animation.setDuration(160);self.animation.valueChanged.connect(self.advance)
        self.animation.finished.connect(self.finish_animation)
        self.geometry_animation=QVariantAnimation(self);self.geometry_animation.setDuration(180)
        self.geometry_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.geometry_animation.valueChanged.connect(self.advance_geometry);self.geometry_animation.finished.connect(self.finish_geometry)
        self.rows_height=2;self.rows.setFixedHeight(2);self.full_height=0;self.setFixedHeight(0);self.visible_ids=()
        self.hide()

    def refresh_watches(self):
        changed=self.watch_ids ^ self.watchlist.ids
        self.watch_ids=self.watchlist.ids
        self.update_rows(changed)

    def bind_page(self,page):
        self.page=page
        page.verticalScrollBar().valueChanged.connect(self.page_scrolled)
        page.verticalScrollBar().rangeChanged.connect(self.schedule_reflow)

    def schedule_reflow(self,*_):
        if self.page and not self.reflow.isActive():
            self.reflow.start(0)

    def page_scrolled(self,*_):
        if not self.adjusting:
            self.anchor=None
        self.schedule_reflow()

    def remember_anchor(self, rows, keep):
        # Lock only while the reader is already down in history. At the
        # top, a new listing should appear normally and move history down.
        self.anchor=None
        area=self.rows.page_rect()
        if area.top()>0 and self.isVisible():
            self.anchor=next(((identity,rect.top()-area.top())
                              for identity,(rect,_) in rows.items()
                              if identity in keep and rect.intersects(area)),None)

    def sync_page(self):
        if not self.page or not self.isVisible():
            return
        if self.anchor:
            identity,y=self.anchor
            item=self.rows_by_id.get(identity)
            if item is not None:
                delta=self.rows.visualItemRect(item).top()-self.rows.page_rect().top()-y
                if delta:
                    bar=self.page.verticalScrollBar()
                    self.adjusting=True
                    try:bar.setValue(bar.value()+delta)
                    finally:self.adjusting=False
        elif self.rows.page_rect().top()>0:
            rows={self.rows.identity(item):(self.rows.visualItemRect(item),1)
                  for item in self.rows.nearby()}
            self.remember_anchor(rows,self.rows_by_id)
        ids=tuple(item.game_id for item in self.visible_items())
        if ids!=self.visible_ids:
            self.visible_ids=ids
            self.changed.emit()

    def moveEvent(self,event):
        super().moveEvent(event)
        self.schedule_reflow()

    def update_rows(self,identities,*,content_changed=True):
        dirty=QRegion();area=self.rows.page_rect().intersected(self.rows.viewport().rect())
        for identity in identities:
            if content_changed:self.rows.pixels.pop(identity,None)
            item=self.rows_by_id.get(identity)
            if item is not None:
                rect=self.rows.visualItemRect(item).intersected(area)
                if not rect.isEmpty():dirty|=QRegion(rect)
        if not dirty.isEmpty():
            invalidate_surface(self.rows.viewport(),dirty);self.rows.viewport().update(dirty)

    def advance(self,value):
        for identity in self.animating:
            if identity in self.rolls:self.rolls[identity].progress=float(value)
        self.update_rows(self.animating)

    def finish_animation(self):
        for identity in self.animating:
            if identity in self.rolls:self.rolls[identity].finish()
        self.animating.clear()

    def advance_geometry(self,value):
        if not enabled(self):self.finish_geometry();return
        before={self.rows.identity(item):self.rows.visualItemRect(item) for item in self.rows.nearby()}
        self.rows.progress=float(value)
        self.setFixedHeight(round(self.height_from+(self.full_height-self.height_from)*float(value)))
        dirty=QRegion();area=self.rows.page_rect().intersected(self.rows.viewport().rect())
        for item in self.rows.nearby():
            identity=self.rows.identity(item)
            if identity in self.rows.motion:
                dirty|=QRegion(self.rows.visualItemRect(item).united(before.get(identity,QRect())).intersected(area))
        if not dirty.isEmpty():
            invalidate_surface(self.rows.viewport(),dirty);self.rows.viewport().update(dirty)
        parent=self.parentWidget()
        if parent and parent.layout():parent.layout().activate()
        self.schedule_reflow()

    def finish_geometry(self):
        self.geometry_animation.stop();affected=set(self.rows.motion);self.rows.motion={};self.rows.progress=1.0
        self.setFixedHeight(self.full_height);self.update_rows(affected,content_changed=False)
        self.schedule_reflow()

    def observe(self,observations,catalog,now,*,active=None):
        if not catalog:return
        current=set()
        promoted={}
        for row in observations:
            item=observed_item(catalog,row)
            if item is None:continue
            identity=item.game_id;current.add(identity);previous=self.entries.get(identity)
            price=row.get('price') or {}
            # A partial OCR read or an occluded listing must never erase the
            # last complete asking price. This is history, not a live verdict.
            complete=compare(item,price.get('quantity'),price.get('mesos'),None).unit_price is not None
            entry=dict(item=item,seen=now,price=dict(price) if complete else previous.get('price') if previous else None)
            self.entries[identity]=entry
            if previous is None or identity not in self.active:promoted[identity]=None
        # Rows arriving together keep their screen order when they retire.
        for identity in reversed(promoted):
            self.entries.move_to_end(identity,last=False)
        self.active=current if active is None else set(active)
        while len(self.entries)>self.limit:
            identity,_=self.entries.popitem();self.rolls.pop(identity,None)

    def refresh(self,market,ttl,now):
        # The active card already owns this identity, including its grace
        # period. Only the projection changes; keep its history and last ask.
        visible=[row for identity,row in self.entries.items() if identity not in self.active]
        quotes={row['item'].game_id:market.cached(row['item']) for row in visible}
        fingerprint=(int(now//5),ttl,tuple((row['item'].game_id,int(row['seen']//10),repr(row['price']),quotes[row['item'].game_id]) for row in visible))
        if fingerprint==self.fingerprint:return
        age_changed=self.fingerprint is None or self.fingerprint[0]!=fingerprint[0]
        self.fingerprint=fingerprint
        old_order=tuple(self.rows_by_id)
        new_order=tuple(row['item'].game_id for row in visible)
        target_height=len(visible)*self.rows.row_height+2
        layout_changed=old_order!=new_order or self.rows_height!=target_height
        if layout_changed:
            self.rows.pressed=None
            self.geometry_animation.stop()
            before={self.rows.identity(item):(self.rows.visualItemRect(item),self.rows.opacity(item))
                    for item in self.rows.nearby()}
        height_from=self.height()
        previous=self.rows_by_id;current={};changed_prices=set()
        identities=set(new_order)
        if layout_changed and self.page:
            self.remember_anchor(before,identities)
        for identity,item in previous.items():
            if identity not in identities:self.rows.takeItem(self.rows.row(item));self.rows.pixels.pop(identity,None)
        for index,row in enumerate(visible):
            identity=row['item'].game_id;item=previous.get(identity)
            if item is None:item=QListWidgetItem();item.setSizeHint(QSize(0,self.rows.row_height));self.rows.insertItem(index,item)
            elif self.rows.row(item)!=index:self.rows.takeItem(self.rows.row(item));self.rows.insertItem(index,item)
            previous_row=item.data(Qt.ItemDataRole.UserRole)
            if (not previous_row or previous_row['item']!=row['item'] or previous_row['price']!=row['price']
                    or int(previous_row['seen']//10)!=int(row['seen']//10)):
                item.setData(Qt.ItemDataRole.UserRole,row)
            quote=quotes[identity];price=quote.price if quote else None
            if item.data(Qt.ItemDataRole.UserRole+1)!=price:item.setData(Qt.ItemDataRole.UserRole+1,price)
            if item.toolTip()!=row['item'].name:item.setToolTip(row['item'].name)
            fresh=bool(quote and quote.fresh(now,ttl))
            if item.data(Qt.ItemDataRole.UserRole+2)!=fresh:item.setData(Qt.ItemDataRole.UserRole+2,fresh)
            roll=self.rolls.setdefault(identity,NumberRoll())
            if roll.set_text(visual_text(style_row.price_text(price)),enabled(self)):changed_prices.add(identity)
            current[identity]=item
        self.rows_by_id=current
        if self.rows_height!=target_height:
            self.rows_height=target_height
            self.rows.setFixedHeight(target_height)
        self.caption.setText(f'Recent items · {len(visible)}')
        self.full_height=self.content.sizeHint().height() if visible else 0
        self.content.resize(self.width(),self.full_height)
        self.content.layout().activate()
        if layout_changed:
            self.rows.doItemsLayout()
            self.schedule_reflow()
        self.setVisible(bool(visible))
        if layout_changed and enabled(self):
            area=self.rows.page_rect();motions={}
            for identity,item in current.items():
                target=self.rows.target_rect(item);old=before.get(identity)
                if old is not None and old[0].intersects(area):
                    offset=old[0].top()-target.top()
                    if offset or old[1]<1:motions[identity]=(offset,old[1])
                elif target.intersects(area):motions[identity]=(-16,0.0)
            self.rows.motion=motions;self.rows.progress=0.0;self.height_from=height_from
            self.geometry_animation.setStartValue(0.0);self.geometry_animation.setEndValue(1.0);self.geometry_animation.start()
        elif layout_changed or not enabled(self):self.finish_geometry()
        if age_changed:self.update_rows(current)
        if changed_prices and enabled(self):
            self.animation.stop()
            for identity in self.animating-changed_prices:
                if identity in self.rolls:self.rolls[identity].finish()
            self.animating=changed_prices
            self.animation.setStartValue(0.0);self.animation.setEndValue(1.0);self.animation.start()
        elif not enabled(self):
            self.animation.stop();self.animating.clear()
            for roll in self.rolls.values():roll.finish()

    def visible_items(self):
        if not self.isVisible():return []
        area=self.rows.viewport().visibleRegion().boundingRect()
        return [item.data(Qt.ItemDataRole.UserRole)['item'] for item in self.rows.nearby() if self.rows.visualItemRect(item).intersects(area)]

    def set_image(self,identity,image,*,animate=False):
        item=self.rows_by_id.get(identity)
        if item is None or image.isNull():return
        scale=self.rows.devicePixelRatioF()
        key=(image.cacheKey(),scale)
        if item.data(Qt.ItemDataRole.UserRole+3)==key:return
        icon=art_icon(image,style_row.ART,scale)
        index=self.rows.indexFromItem(item)
        if animate:icon=self.rows.artwork.icon(index,icon,placeholder_icon(style_row.ART,scale))
        item.setIcon(icon)
        item.setData(Qt.ItemDataRole.UserRole+3,key)
        self.rows.artwork.changed(index)

    def clear(self):
        self.geometry_animation.stop();self.rows.motion={};self.rows.pixels.clear();self.rows.progress=1.0;self.rows_height=2;self.rows.setFixedHeight(2);self.full_height=0;self.setFixedHeight(0)
        self.animation.stop();self.animating.clear();self.entries.clear();self.active.clear();self.rows.clear();self.rows_by_id.clear();self.rolls.clear();self.fingerprint=None
        self.anchor=None;self.visible_ids=()
        self.hide();self.changed.emit()

    def hideEvent(self,event):
        self.finish_geometry()
        self.animation.stop()
        self.animating.clear()
        for roll in self.rolls.values():roll.finish()
        super().hideEvent(event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.content.width()!=self.width():self.content.resize(self.width(),self.full_height)
        self.schedule_reflow()
