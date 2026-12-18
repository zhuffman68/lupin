"""Shared Classic World market publications, with one validated point per UTC date."""
from dataclasses import dataclass
from datetime import datetime, timezone
import gzip
import io
import json
import time
import zlib

from .data import timestamp
from .domain import MAX_MARKET_AGE, WORLD, item_name_matches
from .sale_history import HISTORY_DAYS, MAX_MESOS, SaleDay


ARCHIVE_URL = 'https://github.com/zhuffman68/lupin/releases/download/market-data/lupin-market-v1.json.gz'
ARCHIVE_BACKUP_URL = ARCHIVE_URL.replace('market-v1.json.gz', 'market-previous-v1.json.gz')
DAY = 86_400
MAX_ROWS = 20_000
MAX_PACKED = 8 * 1024 * 1024
MAX_UNPACKED = 32 * 1024 * 1024


def utc_day(stamp):
    return int(stamp // DAY)


@dataclass(frozen=True)
class MarketDay:
    published_at: float
    samples: dict

    @property
    def day(self):
        return utc_day(self.published_at)


@dataclass(frozen=True)
class MarketArchive:
    latest: dict
    days: tuple[MarketDay, ...]


def sample_amount(price, observed, published):
    if price and price <= MAX_MESOS and observed is not None and -300 <= published - observed <= MAX_MARKET_AGE:
        return round(price) or None
    return None


def day_samples(rows, published):
    samples = {}
    for identity, row in rows.items():
        quote = row['quote']
        if (quote['period'] != '24h' or quote['uncertain'] or row['unit'] not in ('item', 'set')
                or quote['sample_count'] < 1):
            continue
        amount = sample_amount(quote['price'], quote['observed_at'], published)
        if amount is not None:
            samples[str(identity)] = [row['name'], row['unit'], amount, quote['sample_count']]
    return samples


def item_sample(samples, item):
    row = samples.get(str(item.game_id))
    if row and (row[1] == 'set') == item.per_set and item_name_matches(item, row[0]):
        return row
    return None


def _valid_sample(identity, row):
    if (not 1 <= len(identity) <= 8 or not identity.isascii() or not identity.isdecimal()
            or identity.startswith('0') or not isinstance(row, list) or len(row) != 4):
        return False
    name, unit, price, count = row
    return (isinstance(name, str) and 1 <= len(name) <= 200 and unit in ('item', 'set')
            and type(price) is int and 0 < price <= MAX_MESOS and type(count) is int and 1 <= count <= 100_000_000)


def decode_archive(packed, now=None, guard=lambda: None):
    if len(packed) > MAX_PACKED:
        raise ValueError('Market archive is too large')
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:
        data = stream.read(MAX_UNPACKED + 1)
    if len(data) > MAX_UNPACKED:
        raise ValueError('Expanded market archive is too large')
    record = json.loads(data)
    if not isinstance(record, dict) or record.get('version') != 1 or record.get('world') != WORLD:
        raise ValueError('Expected a Classic World market archive')
    latest, days = record.get('latest'), record.get('days')
    if not isinstance(latest, dict) or not isinstance(days, list) or not 1 <= len(days) <= HISTORY_DAYS:
        raise ValueError('Market archive is incomplete')
    newest = timestamp(latest.get('generated_at'))
    now = time.time() if now is None else now
    if newest is None or not 0 < newest <= now + 300:
        raise ValueError('Invalid archive publication time')
    first = utc_day(newest) - HISTORY_DAYS + 1
    parsed = []
    for entry in days:
        guard()
        if not isinstance(entry, list) or len(entry) != 2:
            raise ValueError('Invalid archive date entry')
        stamp, samples = entry
        if (type(stamp) not in (int, float) or not 0 < stamp <= newest
                or not first <= utc_day(stamp) or (parsed and parsed[-1].day >= utc_day(stamp))):
            raise ValueError('Invalid or duplicate archive date')
        if not isinstance(samples, dict) or len(samples) > MAX_ROWS or any(
                not _valid_sample(identity, row) for identity, row in samples.items()):
            raise ValueError('Invalid archive market reference')
        parsed.append(MarketDay(stamp, samples))
    if parsed[-1].published_at != newest:
        raise ValueError('Latest prices and archive dates disagree')
    return MarketArchive(latest, tuple(parsed))


def compact_latest(source, meta, rows):
    """Publish only the quote fields used by Lupin and omit unverified aliases."""
    items = []
    for original in source['items']:
        if original.get('catalogId', original['id']) != original['id']:
            continue
        row = rows[int(original['id'].split(':')[1])]
        quote = row['quote']
        observed = quote['observed_at']
        period = original.get('priceBasis')
        items.append({
            'id': original['id'], 'name': row['name'], 'price': quote['price'],
            'priceBasis': period if period in ('24h', 'last10') else None,
            'unitBasis': row['unit'] if row['unit'] in ('item', 'set') else None,
            'priceSales': quote['sample_count'], 'lowData': quote['uncertain'],
            'p25': quote['low'], 'p75': quote['high'],
            'lastSold': datetime.fromtimestamp(observed, timezone.utc).isoformat() if observed is not None else None,
        })
    return {'version': 2, 'kind': 'list', 'preview': False, 'market': WORLD,
            'generated_at': datetime.fromtimestamp(meta['published_at'], timezone.utc).isoformat(), 'items': items}


def encode_archive(latest, days):
    doc = {'version': 1, 'world': WORLD, 'latest': latest,
           'days': [(entry.published_at, entry.samples) for entry in days]}
    data = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    if len(data) > MAX_UNPACKED:
        raise ValueError('Expanded market archive is too large')
    packed = gzip.compress(data, compresslevel=3, mtime=0)
    if len(packed) > MAX_PACKED:
        raise ValueError('Market archive is too large')
    return packed


def read_reference_days(cache, published, item, guard=lambda: None):
    points = []
    with cache.connect() as db:
        rows = db.execute('SELECT published_at, samples FROM market_daily_days '
                          'WHERE world=? AND published_at <= ? ORDER BY day', (WORLD, published))
        for stamp, payload in rows:
            guard()
            sample = item_sample(json.loads(zlib.decompress(payload)), item)
            if sample:
                points.append(SaleDay(datetime.fromtimestamp(stamp, timezone.utc).date(), sample[2], sample[3]))
    return tuple(points)


def prepare_daily(document, previous, day, checked_at):
    from .snapshot import parse_snapshot
    meta, rows = parse_snapshot(document, checked_at)
    published = meta['published_at']
    if utc_day(published) != day:
        raise ValueError('MesoWatch has not published a snapshot for the collection date')
    latest = compact_latest(document, meta, rows)
    oldest = day - HISTORY_DAYS + 1
    retained = tuple(entry for entry in previous.days if oldest <= entry.day < day) if previous else ()
    return encode_archive(latest, (*retained, MarketDay(published, day_samples(rows, published))))
