"""Carry one small, exact-ID reference image across the overlay pipe."""
from base64 import b64decode, b64encode
from functools import lru_cache

from PySide6.QtCore import QObject, QSize, Qt, Signal
from PySide6.QtGui import QImage, QPainter

from .thumbnails import source_url

SIZE = 18
STRIDE = SIZE * 4
BYTE_COUNT = STRIDE * SIZE
IMAGE_FORMAT = QImage.Format.Format_RGBA8888


def encode_icon(image):
    if image.isNull():
        return ''
    image = image.scaled(QSize(SIZE, SIZE), Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.FastTransformation)
    tile = QImage(SIZE, SIZE, IMAGE_FORMAT)
    tile.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tile)
    painter.drawImage((SIZE - image.width()) // 2, (SIZE - image.height()) // 2, image)
    painter.end()
    return b64encode(tile.constBits()).decode('ascii')


@lru_cache(maxsize=8)
def decode_icon(encoded):
    if len(encoded) != (BYTE_COUNT + 2) // 3 * 4:
        return QImage()
    try:
        pixels = b64decode(encoded, validate=True)
    except ValueError:
        return QImage()
    if len(pixels) != BYTE_COUNT:
        return QImage()
    return QImage(pixels, SIZE, SIZE, STRIDE, IMAGE_FORMAT).copy()


class PickupArtwork(QObject):
    changed = Signal()

    def __init__(self, media, parent=None):
        super().__init__(parent)
        self.media = media
        self.url = ''
        self.icon = ''
        media.ready.connect(self.image_ready)

    def for_item(self, item_id):
        url = source_url(item_id) if item_id is not None else ''
        if url != self.url:
            self.url = url
            self.icon = encode_icon(self.media.image(url, scoped=True)) if url else ''
            self.media.observe((url,) if url else (), owner='training-overlay')
        return self.icon

    def image_ready(self, url):
        if url != self.url:
            return
        icon = encode_icon(self.media.image(url, scoped=True))
        if icon and icon != self.icon:
            self.icon = icon
            self.changed.emit()
