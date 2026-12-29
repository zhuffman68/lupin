"""Bounded seller reports. An item sighting always owns its original location."""
import base64
from dataclasses import dataclass
import math
import re

from PySide6.QtCore import QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QImageReader

from .domain import WORLD
from .market_listings import _integer

# The seller view can refresh later than the item list. Permit a labelled
# older position only for a matching shop independently of the item age.
MAX_SHOP_AGE = 2 * 3600


def seller_key(name):
    if isinstance(name, str) and re.fullmatch(r'[a-zA-Z0-9]{1,20}', name):
        key = name.lower()
        if key not in ('discord', 'unknown'):
            return key
    return None


def listing_issue(listing):
    if not seller_key(listing.seller):
        return 'Seller unknown'
    if not listing.channel or listing.picked:
        return 'Channel unconfirmed'
    if not listing.room or not 1 <= listing.room <= 20:
        return 'No verified FM room'
    if listing.status or not listing.up:
        return 'Offer may be gone'
    return ''


@dataclass(frozen=True)
class SellerReport:
    seller: str
    checked: float
    channel: int | None = None
    room: int | None = None
    seen: float | None = None
    pin: tuple | None = None
    unavailable: bool = False

    def warning(self, listing, now):
        """A pin describes a shop location, never the availability of its stock."""
        if issue := listing_issue(listing):
            return issue
        if self.unavailable:
            return 'Position check failed · try Refresh'
        if seller_key(listing.seller) != seller_key(self.seller):
            return 'Seller could not be verified'
        if not self.room or not self.channel:
            return 'Shop location incomplete'
        if (self.room, self.channel) != (listing.room, listing.channel):
            return 'Conflicting location reports'
        if self.seen is None or now-self.seen < -300:
            return 'Shop report time unknown'
        if now-self.seen >= MAX_SHOP_AGE:
            return 'Shop report over 2 hours old'
        return '' if self.pin else 'No verified marker for this room'


def _decode_pin(data, room, rooms=None):
    if not isinstance(data, dict) or not room or data.get('id') != 80002000 + room:
        return None
    x, y = data.get('x'), data.get('y')
    sources = [k for k in ('jpeg', 'webp') if k in data]
    if not all(type(n) in (int, float) and 0 <= n <= 1 for n in (x, y)):
        return None
    if data.get('cached') is True:
        image = rooms.get(room) if rooms and not sources else None
        return (image, x, y) if image is not None and not image.isNull() else None
    if len(sources) != 1:
        return None
    kind = sources[0]
    encoded = data[kind]
    if not isinstance(encoded, str) or not 0 < len(encoded) <= 699052:
        return None
    try:
        raw = base64.b64decode(encoded, validate=True)
    except ValueError:
        return None
    if len(raw) > 524288:
        return None
    if kind == 'webp':
        if (raw[:4] != b'RIFF' or raw[8:12] != b'WEBP'
                or int.from_bytes(raw[4:8], 'little') != len(raw)-8):
            return None
    elif not raw.startswith(b'\xff\xd8'):
        return None
    buffer = QBuffer()
    buffer.setData(raw)
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    decoder = QImageReader(buffer, kind.encode('ascii'))
    decoder.setAutoDetectImageFormat(False)
    size = decoder.size()
    if size.width() < 32 or size.height() < 24 or size.width()*size.height() > 8_000_000:
        return None
    if kind == 'webp' and decoder.imageCount() != 1:
        return None
    if size.width() > 768 or size.height() > 448:
        decoder.setScaledSize(size.scaled(QSize(768,448), Qt.AspectRatioMode.KeepAspectRatio))
    image = decoder.read()
    return None if image.isNull() else (image, x, y)


def parse_seller(data, expected, now, *, rooms=None):
    if (not isinstance(data, dict) or data.get('kind') != 'shop' or type(data.get('v')) is not int or data.get('v') != 1
            or not seller_key(expected) or seller_key(data.get('seller')) != seller_key(expected)
            or data.get('market') != WORLD or not math.isfinite(now)):
        raise ValueError('Unverified shop')
    room = _integer(data.get('room'), high=20)
    channel = _integer(data.get('channel'), high=1000)
    age = _integer(data.get('age'), low=0, high=7*86400)
    seen = None if age is None else now-age
    pin = _decode_pin(data.get('map'), room, rooms) if channel and age is not None and age < MAX_SHOP_AGE else None
    return SellerReport(data['seller'], now, channel, room, seen, pin)
