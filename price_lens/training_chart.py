"""A small inspectable chart for elapsed training time or saved runs."""
from bisect import bisect_left
from math import ceil, floor, log10
from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget
from .motion import enabled
from .experience import clock_text
from .slide_surface import invalidate_surface


def compact(value):
    for scale, suffix in ((1e9,'B'), (1e6,'M'), (1e3,'k')):
        if abs(value) >= scale:
            return f'{value/scale:.1f}'.rstrip('0').rstrip('.')+suffix
    return f'{value:,.2f}'.rstrip('0').rstrip('.')


class TrainingChart(QWidget):
    def __init__(self, caption, parent=None):
        super().__init__(parent)
        self.caption = caption
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Training graph')
        self.setMinimumHeight(91)
        self.points = []
        self.selected = None
        self.key = None
        self.phase = 1
        self.previous_bounds = None
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.setDuration(225)
        self.motion.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.motion.valueChanged.connect(self.advance)
        self.set_series([], None, '#efc17e', '', 'Start tracking to see a graph.')

    def advance(self, value):
        self.phase = value
        invalidate_surface(self)
        self.update()

    def set_series(self, points, average, color, unit, empty, *, markers=(), names=None, span=0, key=None):
        old_bounds=(self.start,self.end) if self.points else None
        self.previous_bounds=None
        self.unit, self.average, self.color, self.empty = unit,average,QColor(color),empty
        self.names = names
        end = points[-1][0] if points else 0
        self.start = max(0,end-span) if span else 0
        self.end = max(self.start+1,end)
        self.points = [(t,v) for t,v in points if t>=self.start]
        self.times = [t for t,_ in self.points]
        self.markers = [(t,m) for t,m in markers if self.start<=t<=end]
        index=self.selected if key==self.key else None
        scroll = old_bounds and self.start>0 and self.start>old_bounds[0] and key==self.key
        if self.isVisible() and enabled(self) and (key!=self.key or scroll) and points:
            self.motion.stop()
            if scroll:self.previous_bounds=old_bounds
            self.phase=0.
            self.motion.start()
        else:
            self.motion.stop()
            self.phase=1.
        self.key=key
        self.inspect(index if index is not None and index<len(self.points) else None)
        self.update()

    def inspect(self, index):
        self.selected = index
        if index is None:
            msg = ''
            if self.average is not None and self.points:
                msg = '– –  Average' if self.caption.property('averageLegend') else f'– –   Average   {self.format(self.average)}'
            elif self.points:
                msg = 'Move over the graph to inspect a point'
        else:
            t,v=self.points[index]
            name = self.names[index] if self.names else clock_text(t)
            notes = [m for at,m in self.markers if abs(t-at)<.1]
            msg = '  ·  '.join([name,self.format(v) if v is not None else 'No measurement',*notes])
        self.caption.setText(msg)
        self.caption.setToolTip(msg)
        self.update()

    def format(self, value):
        return (f'{value:,.2f}' if '%' in self.unit else f'{value:,.0f}') + self.unit

    def bounds(self):
        return QRectF(47,10,max(10,self.width()-57),max(10,self.height()-34))

    def paintEvent(self,event):
        p=QPainter(self)
        try:
            self.draw(p)
        finally:
            p.end()

    def draw(self,p):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor('#b6c4d4'))
        font=p.font();font.setPixelSize(11);p.setFont(font)
        values=[v for t,v in self.points if v is not None]
        if not values:
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,self.empty)
            return
        if self.average is not None:values.append(self.average)
        low,high=min(values+[0]),max(values+[0])
        precision=10**floor(log10(max(.01,high-low)))
        step=next(s*precision for s in (.1,.2,.25,.5,1,2,2.5,5,10) if 4*s*precision>=high-low)
        low,high=floor(low/step)*step,ceil(high/step)*step
        if high==low:high=step
        box=self.bounds()
        def x(t):
            if self.names and len(self.points)==1:return box.center().x()
            shift=(1-self.phase)*(self.end-self.previous_bounds[1]) if self.previous_bounds else 0
            return box.left()+box.width()*(t-self.start+shift)/(self.end-self.start)
        def y(v):
            return box.bottom()-box.height()*(v-low)/(high-low)
        ticks=round((high-low)/step)
        stride=max(1,ceil(15*ticks/max(1,box.height())))
        for i in range(0,ticks+1,stride):
            v=low+step*i
            p.setPen(QColor('#394656'))
            p.drawLine(QPointF(box.left(),y(v)),QPointF(box.right(),y(v)))
            p.setPen(QColor('#a5b4c6'))
            p.drawText(QRectF(0,y(v)-8,40,16),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,compact(v))
        count=min(4,len(self.points)-1) if self.names else 4
        for i in range(count+1):
            t=self.start+(self.end-self.start)*i/max(count,1)
            if self.names:
                t=round(t)
                text=self.names[t].split(' · ')[0]
            else:text=clock_text(t)
            p.drawText(QRectF(max(0,min(self.width()-56,x(t)-28)),box.bottom()+4,56,18),
                       Qt.AlignmentFlag.AlignCenter,text)
        for t,_ in self.markers:
            p.setPen(QPen(QColor('#6c7d94'),1,Qt.PenStyle.DotLine))
            p.drawLine(QPointF(x(t),box.top()),QPointF(x(t),box.bottom()))
        if self.average is not None:
            p.setPen(QPen(QColor('#abbcca'),1,Qt.PenStyle.DashLine))
            p.drawLine(QPointF(box.left(),y(self.average)),QPointF(box.right(),y(self.average)))
        p.save()
        if self.previous_bounds:p.setClipRect(box.adjusted(-3,-3,3,3))
        elif self.phase<1:p.setClipRect(QRectF(0,0,box.left()+box.width()*self.phase,self.height()))
        fill=QLinearGradient(0,box.top(),0,box.bottom())
        tint=QColor(self.color);tint.setAlpha(66);fill.setColorAt(0,tint);tint.setAlpha(4);fill.setColorAt(1,tint)
        segment=[]
        for t,v in [*self.points,(0,None)]:
            if v is not None:
                segment.append(QPointF(x(t),y(v)))
                continue
            if not segment:continue
            line=QPainterPath(segment[0])
            for pt in segment[1:]:line.lineTo(pt)
            area=QPainterPath(line)
            area.lineTo(segment[-1].x(),box.bottom())
            area.lineTo(segment[0].x(),box.bottom())
            p.fillPath(area,fill)
            p.setPen(QPen(self.color,2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(line)
            p.setBrush(self.color)
            for pt in (segment if self.names and len(segment)<60 else segment[-1:]):p.drawEllipse(pt,2.5,2.5)
            segment.clear()
        p.restore()
        if self.selected is not None:
            t,v=self.points[self.selected]
            p.setPen(QColor('#d9e2f0'))
            p.drawLine(QPointF(x(t),box.top()),QPointF(x(t),box.bottom()))
            if v is not None:
                p.setBrush(self.color)
                p.drawEllipse(QPointF(x(t),y(v)),4,4)

    def mouseMoveEvent(self,event):
        if not self.points:return
        box=self.bounds()
        t=self.start+(event.position().x()-box.left())/box.width()*(self.end-self.start)
        i=min(len(self.times)-1,bisect_left(self.times,t))
        if i and t-self.times[i-1]<self.times[i]-t:i-=1
        if i!=self.selected:self.inspect(i)

    def leaveEvent(self,event):
        self.inspect(None)

    def keyPressEvent(self,event):
        if self.points and event.key() in (Qt.Key.Key_Left,Qt.Key.Key_Right):
            i=self.selected if self.selected is not None else len(self.points)-1
            self.inspect(max(0,min(len(self.points)-1,i+(1 if event.key()==Qt.Key.Key_Right else -1))))
            return
        super().keyPressEvent(event)

    def hideEvent(self,event):
        self.motion.stop()
        self.phase=1
        self.previous_bounds=None
        super().hideEvent(event)
