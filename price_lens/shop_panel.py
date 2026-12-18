"""One inline position map shared by every row of the listing viewport."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from .domain import age_text
from .motion import MotionLabel
from .refresh_ui import RefreshGlyph
from .shop_detail import listing_issue
from .market_listings import LISTING_TTL


class ShopMap(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.pin = None
        self.setFixedHeight(114)
        self.setAccessibleName('Last reported shop position')
        self.hide()

    def paintEvent(self, event):
        if not self.pin:
            return
        image, fx, fy = self.pin
        canvas = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        ratio = min(canvas.width()/image.width(), canvas.height()/image.height())
        target = QRectF(0, 0, image.width()*ratio, image.height()*ratio)
        target.moveCenter(canvas.center())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(target, image)
        point = QPointF(target.left()+fx*target.width(), target.top()+fy*target.height())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#111829'), 3))
        painter.setBrush(QColor('#f36240'))
        painter.drawEllipse(point, 6, 6)
        painter.setPen(QPen(QColor('#fff3cb'), 2))
        painter.drawEllipse(point, 5, 5)
        painter.end()


class ShopPanel(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName('shopPosition')
        self.setStyleSheet('QFrame#shopPosition {background:#1c2737;border:1px solid #41546b;border-radius:7px;}')
        body = QVBoxLayout(self)
        body.setContentsMargins(4, 4, 4, 4)
        body.setSpacing(2)
        self.map = ShopMap(self)
        self.notice = MotionLabel('')
        self.notice.setStyleSheet('background:transparent;color:#edc78e;font-size:11px;')
        self.notice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notice.setWordWrap(True)
        body.addWidget(self.map)
        body.addWidget(self.notice)
        self.notice.setContentsMargins(21,0,21,0)
        self.indicator=RefreshGlyph(self)
        self.indicator.move(7,6)
        self.listing=None
        self.report=None

    def present(self, listing, report, now):
        issue=listing_issue(listing)
        if self.listing != listing:
            self.indicator.motion.reset()
            self.listing=listing
            self.report=None
        loading=not issue and report is None
        self.indicator.motion.set_busy(loading,failed=bool(report and report.warning(listing,now)))
        if report:
            self.report=report
        elif loading and self.report and not self.report.warning(listing,now):
            report=self.report
        message = issue or 'Loading position…'
        pin = None
        if report:
            message = report.warning(listing, now)
            if not message:
                pin = report.pin
                if (listing.approximate or now-listing.last_seen >= LISTING_TTL
                        or abs(report.seen-listing.last_seen) > 300 or now-report.seen >= LISTING_TTL):
                    message = f'Last known position · {age_text(max(0, now-report.seen))} ago'
        self.notice.setText(message)
        self.notice.setVisible(bool(message))
        if self.map.pin is not pin:
            self.map.pin = pin
            self.map.setVisible(pin is not None)
            self.map.update()
        self.ensurePolished()
        self.layout().invalidate()
