"""Bounded, cached Classic World item images. Separate from price API demand."""
from functools import lru_cache
import struct
import time

from PySide6.QtCore import QEvent, QModelIndex, QObject, QPersistentModelIndex, QPointF, QRect, QRectF, QSize, Signal, QTimer, QVariantAnimation, Qt
from PySide6.QtGui import QColor, QIcon, QIconEngine, QImage, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QWidget
from .motion import enabled
from .slide_surface import invalidate_surface

BASE='https://osmsdataexplorer.com/data/current/images/items/'
MAX_BYTES=256*1024
REVEAL_SECONDS = .120


def paint_placeholder(painter, area):
    center = area.center()
    size = min(area.width(), area.height())
    painter.setPen(QColor('#73849b'))
    left, top = center.x() - size * .19, center.y() - size * .24
    painter.drawRoundedRect(QRectF(left, top, size * .38, size * .48), 2, 2)
    painter.drawLine(QPointF(left, top + size * .35), QPointF(center.x() - size * .05, center.y() - size * .06))
    painter.drawLine(QPointF(center.x() - size * .05, center.y() - size * .06), QPointF(left + size * .38, center.y() + size * .17))


def paint_art(painter, area, image, scale=1.0):
    pixels = QSize(round(area.width() * scale), round(area.height() * scale))
    fit = min(pixels.width() / image.width(), pixels.height() / image.height())
    size = image.size() * int(fit) if fit >= 1 else image.size().scaled(pixels, Qt.AspectRatioMode.KeepAspectRatio)
    width, height = size.width() / scale, size.height() / scale
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
    painter.drawImage(QRectF(area.x() + (area.width() - width) / 2, area.y() + (area.height() - height) / 2,
                             width, height), image)


def art_icon(image, size, scale):
    tile = QPixmap(round(size * scale), round(size * scale))
    tile.setDevicePixelRatio(scale)
    tile.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tile)
    area = QRectF(0, 0, size, size)
    if image.isNull():
        paint_placeholder(painter, area)
    else:
        paint_art(painter, area, image, scale)
    painter.end()
    icon = QIcon(tile)
    icon.addPixmap(tile, QIcon.Mode.Disabled)
    return icon


@lru_cache(maxsize=16)
def placeholder_icon(size, scale):
    return art_icon(QImage(), size, scale)


class _RevealIcon(QIconEngine):
    """Paint into the same decoration slot at every step of a short fade."""

    def __init__(self, art, placeholder, state):
        super().__init__()
        self.art, self.placeholder, self.state = art, placeholder, state

    def clone(self):
        return _RevealIcon(self.art, self.placeholder, self.state)

    def actualSize(self, size, mode, state):
        return self.art.actualSize(size, mode, state)

    def paint(self, painter, rect, mode, state):
        alpha = self.state[1]
        if alpha >= 1.0:
            self.art.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
            return
        painter.save()
        opacity = painter.opacity()
        painter.setOpacity(opacity * (1.0 - alpha))
        self.placeholder.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        painter.setOpacity(opacity * alpha)
        self.art.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        painter.restore()

    def pixmap(self, size, mode, state):
        tile = QPixmap(size)
        tile.fill(Qt.GlobalColor.transparent)
        painter = QPainter(tile)
        self.paint(painter, QRect(0, 0, size.width(), size.height()), mode, state)
        painter.end()
        return tile


class ThumbnailReveals(QObject):
    """One short, visible-only paint clock per artwork viewport."""

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.pending = {}
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.advance)
        view.installEventFilter(self)

    def area(self, index):
        view = self.view
        current = QModelIndex(index)
        if hasattr(view, 'itemFromIndex'):
            row = view.visualItemRect(view.itemFromIndex(current))
        else:
            row = view.visualRect(current)
        # Includes the left inset and the largest decoration slot. Keep
        # motion damage away from the price, count and title columns.
        row.setWidth(min(52, row.width()))
        return row.intersected(view.viewport().rect())

    def icon(self, index, art, placeholder):
        if not index.isValid() or not enabled(self.view) or self.area(index).isEmpty():
            return art
        key = QPersistentModelIndex(index)
        earlier = self.pending.get(key)
        if earlier:
            earlier[1] = 1.0
        state = [time.monotonic(), 0.0]
        self.pending[key] = state
        if not self.timer.isActive():
            self.timer.start()
        return QIcon(_RevealIcon(art, placeholder, state))

    def changed(self, index):
        if index.isValid() and self.view.isVisible():
            rect = self.area(index)
            if not rect.isEmpty():
                invalidate_surface(self.view.viewport(), rect)

    def advance(self):
        visible = enabled(self.view)
        now = time.monotonic()
        viewport = self.view.viewport()
        damage = QRegion()
        for index, state in tuple(self.pending.items()):
            rect = self.area(index) if index.isValid() else QRect()
            elapsed = (now - state[0]) / REVEAL_SECONDS
            state[1] = min(1.0, elapsed) if visible and not rect.isEmpty() else 1.0
            damage |= QRegion(rect)
            if state[1] == 1.0:
                del self.pending[index]
        if not damage.isEmpty():
            viewport.update(damage)
            invalidate_surface(viewport, damage.boundingRect())
        if not self.pending:
            self.timer.stop()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Hide:
            for state in self.pending.values():
                state[1] = 1.0
            self.pending.clear()
            self.timer.stop()
        return False


def source_url(item_id):
    if not isinstance(item_id,int) or isinstance(item_id,bool) or not 1<=item_id<=99999999:raise ValueError('Invalid item ID')
    return BASE+f'{item_id:08d}.png'


def decode(data):
    if len(data)<24 or len(data)>MAX_BYTES or data[:8]!=b'\x89PNG\r\n\x1a\n':return QImage()
    width,height=struct.unpack('>II',data[16:24])
    if not 1<=width<=512 or not 1<=height<=512:return QImage()
    return QImage.fromData(data,'PNG')


class ThumbnailCache(QObject):
    """Exact-ID adapter to the shared disk/network/decoded-image service."""
    ready=Signal(int)

    def __init__(self,folder,parent=None,base_url=None,*,media=None):
        super().__init__(parent)
        from .reference_media import ReferenceMedia
        from .reference_data import image_url
        self.base_url=base_url;self.closed=False;self.owned=media is None
        if base_url and not base_url.startswith('http://127.0.0.1:'):raise ValueError('Only isolated loopback image fixtures may override the source')
        validator=(lambda url:url if url.startswith(base_url) else '') if base_url else image_url
        self.media=media or ReferenceMedia(folder,self,validator=validator,concurrency=2)
        self.media.ready.connect(self.on_ready)

    def url(self,item_id):
        source_url(item_id)  # Validate exactly the same IDs on either route.
        return self.base_url+f'{item_id:08d}.png' if self.base_url else source_url(item_id)

    def image(self,item_id):
        return self.media.image(self.url(item_id))

    def observe(self,items):
        if not self.closed:self.media.observe([self.url(item.game_id) for item in list(items)[:16]],owner='prices')

    @property
    def active(self):
        pending=dict(self.media.active)
        for url in self.media.processing:pending[url]=True
        if self.media.io_active and not self.media.io_active.startswith('@'):pending[self.media.io_active]=True
        for url in self.media.io_queue:
            if not url.startswith('@'):pending[url]=True
        return pending

    @property
    def queue(self):return self.media.queue

    def on_ready(self,url):
        prefix=self.base_url or BASE
        if not self.closed and url.startswith(prefix) and url.endswith('.png'):
            name=url[len(prefix):-4]
            if name.isdecimal():self.ready.emit(int(name))

    def close(self):
        if self.closed:return
        self.closed=True
        if self.owned:self.media.close()
        else:self.media.observe([],owner='prices')


class ItemImage(QWidget):
    def __init__(self,parent=None,*,size=42,framed=True):
        super().__init__(parent);self.setFixedSize(size,size);self.image=QImage();self.alpha=1.0
        self.framed=framed
        self.animation=QVariantAnimation(self);self.animation.setDuration(120)
        self.animation.valueChanged.connect(self.advance)
        self.setToolTip('Classic World item image')

    def advance(self,value):
        if enabled(self):
            self.alpha=float(value)
        else:
            self.animation.stop();self.alpha=1.0
        invalidate_surface(self);self.update()

    def set_image(self,image,*,animate=False):
        if self.image.cacheKey()==image.cacheKey():return
        self.animation.stop();self.image=image
        if animate and enabled(self) and not image.isNull():self.animation.setStartValue(0.0);self.animation.setEndValue(1.0);self.animation.start()
        else:self.alpha=1.0
        invalidate_surface(self)
        self.update()

    def paintEvent(self,event):
        painter=QPainter(self)
        area=QRectF(self.rect())
        if self.framed:
            painter.setPen(QColor('#3c4b5f'));painter.setBrush(QColor('#222c3b'))
            painter.drawRoundedRect(area.adjusted(1,1,-1,-1),5,5)
            area=area.adjusted(5,5,-5,-5)
        alpha = self.alpha if self.alpha < 1.0 and enabled(self) else 1.0
        if self.image.isNull() or alpha < 1.0:
            painter.setOpacity(1.0 if self.image.isNull() else 1.0 - alpha)
            paint_placeholder(painter, area)
        if not self.image.isNull():
            painter.setOpacity(alpha)
            paint_art(painter, area, self.image, self.devicePixelRatioF())

    def hideEvent(self,event):self.animation.stop();self.alpha=1.0;super().hideEvent(event)
