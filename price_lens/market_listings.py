"""Exact Classic World shop sightings, independent of sale-price snapshots."""
from dataclasses import dataclass
from datetime import datetime, timezone
import math
import re
import time

from .data import timestamp
from .domain import WORLD, item_name_matches

LISTING_TTL = 900
# Transport safety limit. Incomplete tables fail instead of silently truncating.
MAX_TABLE_ROWS = 8192
PAGE_ORDER = 'where-to-buy-v1'


def provider_id(item):
    if type(item.game_id) is not int or not 0 < item.game_id < 100000000:
        raise ValueError('Invalid item identity')
    return f'{"cash" if item.cash else "basil"}:{item.game_id:08d}'


def valid_provider_id(identity):
    return isinstance(identity, str) and bool(re.fullmatch(r'(?:basil|cash):\d{8}', identity))


@dataclass(frozen=True)
class ShopListing:
    seller: str
    location: str
    channel: int | None
    room: int | None
    price: int | float
    quantity: int
    stock: int | None
    last_seen: float
    up: bool = True
    copies: int = 1
    picked: bool = False
    manual: bool = False
    status: str = ''
    approximate: bool = False
    near: bool = False
    printed_each: str = ''

    @property
    def place(self):
        location = f'FM {self.room}' if self.room is not None else self.location
        channel = f'CH {self.channel}' + ('?' if self.picked else '') if self.channel else ''
        return ' · '.join(part for part in (location, channel) if part) or 'Location unknown'


@dataclass(frozen=True)
class LiveSightings:
    published_at: float
    rows: tuple[ShopListing, ...]


@dataclass(frozen=True)
class ListingSnapshot:
    identity: str
    checked_at: float
    published_at: float
    rows: tuple[ShopListing, ...]
    more: bool = False
    live: LiveSightings | None = None
    page_order: bool = False
    expected_count: int | None = None


def _integer(value, low=1, high=2147483647):
    return value if type(value) is int and low <= value <= high else None


def _text(value, maximum):
    return value.strip() if isinstance(value, str) and len(value) <= maximum and not any(ord(c) < 32 for c in value) else ''


def _listing(row, now, published, *, live=False, allow_bundle=False):
    if not isinstance(row, dict) or type(row.get('up')) is not bool:
        return None
    price = _integer(row.get('price'))
    quantity = _integer(row.get('qty'))
    # A few bundles show an explicit decimal unit amount on the page.
    # Require its exact printed form, including after a disk round trip.
    printed = row.get('printedEach', '')
    if printed != '':
        if (not allow_bundle or not quantity or quantity <= 1
                or not isinstance(printed, str) or len(printed) > 20
                or not re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\.[0-9]{1,4}', printed)):
            return None
        amount = float(printed.replace(',', ''))
        if type(row.get('price')) is not float or not 0 < amount == row['price'] <= 2147483647:
            return None
        price = amount
    stock = _integer(row.get('stock'), 0)
    seen = timestamp(row.get('seen' if live else 'lastSeen'))
    seller = _text(row.get('seller'), 80)
    if price is None or quantity is None or not seller or seen is None or not 0 < seen <= min(now, published) + 300:
        return None
    copies = _integer(row.get('copies', 1))
    status = row.get('status', '')
    flags = [row.get(key, False) for key in ('picked', 'manual', 'approximate', 'near')]
    if not copies or status not in ('', 'gone', 'likely', 'reported') or not all(type(x) is bool for x in flags):
        return None
    picked, manual, approximate, near = flags
    return ShopListing(seller, _text(row.get('map' if live else 'location'), 160),
                       _integer(row.get('channel'), high=1000),
                       _integer(row.get('room' if live else 'channelRoom'), high=1000),
                       price, quantity, stock, seen, row['up'] and stock != 0,
                       copies, picked, manual, status, approximate, near, printed)


def _live_sightings(document, identity, now):
    if (not isinstance(document, dict) or type(document.get('v')) is not int or document['v'] != 1
            or document.get('market') != WORLD or document.get('id') != identity):
        return None
    published = timestamp(document.get('generated_at'))
    source = document.get('rows')
    if published is None or not 0 < published <= now + 300 or not isinstance(source, list) or len(source) > MAX_TABLE_ROWS:
        return None
    rows = tuple(row for raw in source if (row := _listing(raw, now, published, live=True)) is not None)
    return LiveSightings(published, rows) if rows or not source else None


def _offer_key(row):
    location = row.location.casefold() if row.room is None else row.room
    return row.seller.casefold(), row.channel, location, row.price, row.quantity


def validated_publication(document, item, checked_at=None):
    now = time.time() if checked_at is None else checked_at
    if not isinstance(now, (int, float)) or not math.isfinite(now):
        raise ValueError('Invalid listing check time')
    identity = provider_id(item)
    if (not isinstance(document, dict) or document.get('version') != 2
            or document.get('kind') != 'item' or document.get('market') != WORLD
            or document.get('id') != identity):
        raise ValueError('Expected exact Classic World item listings')
    catalog = document.get('catalog')
    if (not isinstance(catalog, dict) or catalog.get('id') != identity
            or catalog.get('catalogId') != identity
            or not isinstance(catalog.get('name'), str) or not 1 <= len(catalog['name']) <= 200
            or not item_name_matches(item, catalog['name'])
            or catalog.get('unitBasis') != ('set' if item.per_set else 'item')):
        raise ValueError('Listing item identity or units are unverified')
    published = timestamp(document.get('generated_at'))
    if published is None or not 0 < published <= now + 300:
        raise ValueError('Invalid listing publication time')
    return published


def parse_listings(document, item, checked_at=None, *, previous_live=None):
    now = time.time() if checked_at is None else checked_at
    published = validated_publication(document, item, now)
    identity = provider_id(item)
    source = document.get('listings')
    if 'listingMode' in document:
        # MesoWatch has already combined the sources, assigned channel
        # confidence, grouped copies and ordered these rows for display.
        # A snapshot timestamp can predate even the first displayed offer.
        if (document['listingMode'] != PAGE_ORDER or not isinstance(source, list)
                or len(source) > MAX_TABLE_ROWS or type(document.get('listingCount')) is not int
                or document['listingCount'] != len(source) or document.get('truncated')
                or document.get('listingError')):
            raise ValueError('Incomplete Where to buy table')
        rows = tuple(_listing(row, now, now, allow_bundle=not item.per_set) for row in source)
        if any(row is None or (not row.up and row.status != 'gone') for row in rows):
            raise ValueError('Invalid Where to buy row')
        return ListingSnapshot(identity, now, published, rows, page_order=True)

    # Earlier cache documents and older installed helpers only supply raw
    # observations. Keep those available until a complete page replaces them.
    if not isinstance(source, list) or len(source) > MAX_TABLE_ROWS:
        raise ValueError('Invalid shop listing list')
    offers = {}
    for row in source:
        if not isinstance(row, dict):
            raise ValueError('Invalid shop listing')
        listing = _listing(row, now, published)
        if listing and listing.up:
            key = _offer_key(listing)
            previous = offers.get(key)
            if previous is None or listing.last_seen > previous.last_seen:
                offers[key] = listing
    live = _live_sightings(document.get('live'), identity, now)
    if (previous_live and previous_live.published_at <= now + 300
            and (live is None or previous_live.published_at > live.published_at)):
        live = previous_live
    if live:
        for listing in live.rows:
            key = _offer_key(listing)
            previous = offers.get(key)
            if previous is None or (listing.last_seen, not listing.up) >= (previous.last_seen, not previous.up):
                offers[key] = listing
    ordered = sorted((row for row in offers.values() if row.up),
                     key=lambda row: (-row.last_seen, row.price, row.seller, row.place))
    return ListingSnapshot(identity, now, published, tuple(ordered), bool(document.get('truncated')), live)


def compact_document(document, snapshot):
    """Persist only sighting data; never retain the detail feed's sale history."""
    result = {key: document.get(key) for key in ('version', 'kind', 'market', 'id', 'generated_at')}
    result['catalog'] = {key: document['catalog'][key] for key in ('id','catalogId','name','unitBasis')}
    if snapshot.page_order:
        result.update(listingMode=PAGE_ORDER, listingCount=len(snapshot.rows))
        result['listings'] = [
            dict(seller=row.seller, location=row.location, channel=row.channel, channelRoom=row.room,
                 price=row.price, qty=row.quantity, stock=row.stock, up=row.up, copies=row.copies,
                 picked=row.picked, manual=row.manual, status=row.status, approximate=row.approximate,
                 near=row.near, printedEach=row.printed_each, lastSeen=datetime.fromtimestamp(row.last_seen, timezone.utc).isoformat())
            for row in snapshot.rows]
        return result
    live_rows = set(snapshot.live.rows) if snapshot.live else set()
    result['listings'] = [dict(seller=row.seller, location=row.location, channel=row.channel,
                              channelRoom=row.room, price=row.price, qty=row.quantity, stock=row.stock,
                              lastSeen=datetime.fromtimestamp(row.last_seen,timezone.utc).isoformat(), up=True)
                          for row in snapshot.rows if row not in live_rows]
    if snapshot.live:
        result['live'] = dict(v=1, market=WORLD, id=snapshot.identity,
            generated_at=datetime.fromtimestamp(snapshot.live.published_at, timezone.utc).isoformat(),
            rows=[dict(seller=row.seller, map=row.location, channel=row.channel, room=row.room,
                       price=row.price, qty=row.quantity, stock=row.stock, up=row.up,
                       seen=datetime.fromtimestamp(row.last_seen, timezone.utc).isoformat()) for row in snapshot.live.rows])
    result['truncated'] = snapshot.more
    return result
