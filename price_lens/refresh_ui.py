"""Local refresh feedback. No polling, layout changes or timers while hidden."""
from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QPushButton, QStyle, QStyleOptionButton, QStylePainter, QWidget
from shiboken6 import isValid

from .motion import enabled
from .slide_surface import invalidate_surface


class RefreshMotion(QObject):
    """One operation, with a delay before first paint and a short terminal state."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.window = None
        self.busy = False
        self.state = 'idle'
        self.phase = 0.
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.timeout)
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(900)
        self.animation.setLoopCount(-1)
        self.animation.setStartValue(0.)
        self.animation.setEndValue(1.)
        self.animation.valueChanged.connect(self.advance)
        host.installEventFilter(self)

    def set_busy(self, busy, failed=False):
        if self.busy == bool(busy):
            return
        self.busy = bool(busy)
        if self.busy:
            self.reset_visual()
            self.sync()
        elif self.state == 'busy' and self.visible():
            self.animation.stop()
            self.state = 'error' if failed else 'success'
            self.timer.start(1200)
            self.redraw()
        else:
            self.reset_visual()

    def reset(self):
        self.busy = False
        self.reset_visual()

    def reset_visual(self):
        self.timer.stop()
        self.animation.stop()
        self.phase = 0.
        if self.state != 'idle':
            self.state = 'idle'
            self.redraw()

    def visible(self):
        return self.host.isVisible() and not self.host.window().isMinimized()

    def sync(self):
        if not self.visible():
            self.reset_visual()
        elif self.busy:
            if self.state == 'idle':
                if not self.timer.isActive():
                    self.timer.start(150)
            elif enabled(self.host):
                if self.animation.state() != self.animation.State.Running:
                    self.animation.start()
            else:
                self.animation.stop()
                self.phase = 0.
                self.redraw()

    def timeout(self):
        if self.busy and self.visible():
            self.state = 'busy'
            self.sync()
            self.redraw()
        else:
            self.reset_visual()

    def advance(self, value):
        if not self.busy or not enabled(self.host):
            self.sync()
            return
        self.phase = float(value)
        self.redraw()

    def redraw(self):
        invalidate_surface(self.host)
        self.host.update()

    def eventFilter(self, watched, event):
        kind = event.type()
        if watched is self.host and kind == QEvent.Type.Show:
            window = self.host.window()
            if window is not self.window:
                if self.window is not None and isValid(self.window) and self.window is not self.host:
                    self.window.removeEventFilter(self)
                self.window = window
                if window is not self.host:
                    window.installEventFilter(self)
            self.sync()
        elif kind == QEvent.Type.Hide:
            self.reset_visual()
        elif kind == QEvent.Type.WindowStateChange:
            self.sync()
        return False

    def draw(self, painter, idle):
        color = {'busy':'#e9b964', 'error':'#f0a657', 'success':'#8fdbb9'}.get(self.state, idle)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(color), 1.65, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.state == 'error':
            painter.drawPolyline(QPolygonF([QPointF(8,2),QPointF(14.5,14),QPointF(1.5,14),QPointF(8,2)]))
            painter.drawLine(QPointF(8,6.6),QPointF(8,9.3))
            painter.drawPoint(QPointF(8,11.7))
        elif self.state == 'success':
            painter.drawPolyline(QPolygonF([QPointF(2.5,8.5),QPointF(6.3,12),QPointF(13.5,4)]))
        else:
            painter.translate(8,8)
            painter.rotate(self.phase*360)
            painter.drawArc(QRectF(-5.4,-5.4,10.8,10.8),35*16,286*16)
            painter.drawPolyline(QPolygonF([QPointF(1,-3.1),QPointF(4.6,-3.1),QPointF(4.6,-6.7)]))


class RefreshButton(QPushButton):
    """Use a fixed icon slot, even if the button is disabled during a request."""
    def __init__(self, text=''):
        super().__init__(text)
        self.setAutoDefault(False)
        self.motion = RefreshMotion(self)
        self.setIconSize(QSize(16,16))
        self.setIcon(self.symbol())
        if not text:
            self.setFixedSize(26,24)
            self.setStyleSheet('QPushButton{padding:0;min-height:0;border-radius:5px;}')

    def symbol(self):
        ratio = self.devicePixelRatioF()
        side = round(16*ratio)
        image = QPixmap(side,side)
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        self.motion.draw(painter, '#eac27d' if self.underMouse() else
                         '#b5c5da' if self.isEnabled() else '#73859b')
        painter.end()
        icon = QIcon(image)
        icon.addPixmap(image,QIcon.Mode.Disabled)
        return icon

    def paintEvent(self, event):
        # Replacing the actual icon every frame would invalidate the layout.
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.icon = self.symbol()
        painter = QStylePainter(self)
        painter.drawControl(QStyle.ControlElement.CE_PushButton,option)
        painter.end()


class RefreshGlyph(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedSize(16,16)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.motion = RefreshMotion(self)

    def paintEvent(self, event):
        if self.motion.state != 'idle':
            painter = QPainter(self)
            self.motion.draw(painter,'#b5c5da')
            painter.end()
