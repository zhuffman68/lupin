"""Local, atomic Classic World price snapshots. No browser or capture dependencies."""
from dataclasses import asdict, dataclass
import json
import re
import time
import zlib

from .data import timestamp
from .domain import Quote, WORLD, item_name_matches, number
from .market_archive import DAY, MAX_ROWS, day_samples, decode_archive
from .market_lookup import LookupResult


# A small grace period covers publication lag around the daily collection time.
MAX_REFERENCE_AGE = DAY + 3600


def parse_snapshot(document, checked_at=None):
    checked_at = time.time() if checked_at is None else checked_at
    if (not isinstance(document, dict) or document.get("market") != WORLD
            or document.get("preview") is not False or document.get("version") != 2
            or document.get("kind") != "list"):
        raise ValueError("Expected the live Classic World price list")
    published = timestamp(document.get("generated_at"))
    if not published or published > checked_at + 300:
        raise ValueError("Invalid market publication time")
    source_rows = document.get("items")
    if not isinstance(source_rows, list) or not 1 <= len(source_rows) <= MAX_ROWS:
        raise ValueError("Invalid market item list")
    rows = {}
    excluded_aliases = 0
    for row in source_rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid market item")
        identity = row.get("id", "")
        match = re.fullmatch(r"(?:basil|cash):(\d{8})", identity) if isinstance(identity, str) else None
        name = row.get("name")
        catalog_id = row.get("catalogId", identity)
        if (not match or not isinstance(catalog_id, str)
                or not re.fullmatch(r"(?:basil|cash):\d{8}", catalog_id)
                or not isinstance(name, str) or not 1 <= len(name) <= 200):
            raise ValueError("Invalid market item identity")
        # The source can include an alias whose listing ID differs from its
        # catalog ID. Neither identity is proven for our exact-ID prices, so
        # omit that row without blocking unrelated, independently valid rows.
        if catalog_id != identity:
            excluded_aliases += 1
            continue
        game_id = int(match[1])
        if game_id <= 0 or game_id in rows:
            raise ValueError("Duplicate market item identity")
        count = row.get("priceSales", 0)
        count = count if type(count) is int and 0 <= count <= 100000000 else 0
        price = number(row.get("price"))
        period = row.get("priceBasis")
        unit = row.get("unitBasis")
        # Lifetime sales, NX retail values and unknown units are never prices.
        uncertain = (row.get("lowData") is not False or bool(row.get("scrolledOnly"))
                     or period not in ("24h", "last10") or unit not in ("item", "set"))
        source_period = '24h' if period == '24h' else 'last 10 sales' if period == 'last10' else 'unknown window'
        quote = Quote(game_id, price, checked_at, timestamp(row.get("lastSold")), count,
                      "MesoWatch", "https://meso.watch/", source_period,
                      basis="observed shop sales", low=number(row.get("p25")),
                      high=number(row.get("p75")), per_set=unit == "set",
                      uncertain=uncertain, published_at=published, valid_until=published + MAX_REFERENCE_AGE)
        rows[game_id] = {"name": name, "unit": unit, "quote": asdict(quote)}
    if not rows:
        raise ValueError("No exact market item identities")
    meta = {"checked_at": checked_at, "published_at": published, "rows": len(rows),
            "priced": sum(row["quote"]["price"] is not None for row in rows.values())}
    if excluded_aliases:
        meta["excluded_aliases"] = excluded_aliases
    return meta, rows


@dataclass(frozen=True)
class SnapshotGeneration:
    """Owned by preparation until delivered; readers never mutate these rows."""
    meta: dict | None = None
    rows: dict | None = None
    archive_published: float | None = None


class SnapshotStore:
    def __init__(self, cache):
        self.cache = cache
        with cache.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS market_snapshot_meta (world TEXT PRIMARY KEY, payload TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS market_snapshot_rows (world TEXT, game_id INTEGER, payload TEXT, PRIMARY KEY(world,game_id))")
            db.execute('''CREATE TABLE IF NOT EXISTS market_daily_days (
                world TEXT NOT NULL, day INTEGER NOT NULL, published_at REAL NOT NULL,
                samples BLOB NOT NULL, PRIMARY KEY(world, day)
            )''')
        self.reload()

    def reload(self):
        with self.cache.connect() as db:
            meta = db.execute("SELECT payload FROM market_snapshot_meta WHERE world=?", (WORLD,)).fetchone()
            rows = db.execute("SELECT game_id,payload FROM market_snapshot_rows WHERE world=?", (WORLD,)).fetchall()
            self.archive_published, = db.execute('SELECT MAX(published_at) FROM market_daily_days WHERE world=?', (WORLD,)).fetchone()
        self.meta = json.loads(meta[0]) if meta else None
        self.rows = {identity: json.loads(payload) for identity, payload in rows}
        if self.meta:
            deadline = self.meta['published_at'] + MAX_REFERENCE_AGE
            for row in self.rows.values():
                row['quote']['valid_until'] = deadline

    def save(self, document, checked_at=None):
        generation=self.prepare(document,checked_at)
        self.adopt(generation)
        return generation.meta

    def prepare(self, document, checked_at=None, guard=lambda:None):
        """Validate/persist off-thread, without touching the GUI's active view."""
        guard()
        meta, rows = parse_snapshot(document, checked_at)
        return self._persist(meta, rows, (), guard)

    def prepare_archive(self, packed, checked_at=None, guard=lambda:None):
        guard()
        archive = decode_archive(packed, checked_at, guard)
        meta, rows = parse_snapshot(archive.latest, checked_at)
        newest = archive.days[-1]
        if newest.samples != day_samples(rows, meta['published_at']):
            raise ValueError('Latest prices and archive samples disagree')
        days = []
        for entry in archive.days:
            guard()
            payload = json.dumps(entry.samples, ensure_ascii=False, separators=(',', ':')).encode()
            days.append((WORLD, entry.day, entry.published_at, zlib.compress(payload, 3)))
        return self._persist(meta, rows, days, guard)

    def _persist(self, meta, rows, days, guard):
        # Validate everything first, then replace the complete generation in one
        # transaction. A failed download/parse/write leaves the last good copy.
        encoded = []
        for identity, row in rows.items():
            # The deadline is derived from the publication when loading. Keep
            # the on-disk quote compatible with older installed versions.
            quote = row['quote'].copy()
            quote.pop('valid_until', None)
            encoded.append((WORLD, identity, json.dumps({**row, 'quote': quote}, allow_nan=False)))
        archive_published = days[-1][2] if days else None
        with self.cache.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            guard()
            saved = db.execute('SELECT payload FROM market_snapshot_meta WHERE world=?', (WORLD,)).fetchone()
            previous = json.loads(saved[0])['published_at'] if saved else None
            published = meta['published_at']
            if days:
                installed, = db.execute('SELECT MAX(published_at) FROM market_daily_days WHERE world=?', (WORLD,)).fetchone()
                if installed is not None and archive_published < installed:
                    raise ValueError('Shared archive is older than the saved copy')
                if archive_published != installed:
                    db.execute('DELETE FROM market_daily_days WHERE world=?', (WORLD,))
                    db.executemany('INSERT INTO market_daily_days VALUES (?,?,?,?)', days)
                if previous is not None and published <= previous:
                    guard()
                    return SnapshotGeneration(archive_published=archive_published)
            elif previous is not None and published < previous:
                raise ValueError("Market snapshot is older than the saved copy")
            db.execute("DELETE FROM market_snapshot_rows WHERE world=?", (WORLD,))
            db.executemany("INSERT INTO market_snapshot_rows VALUES (?,?,?)", encoded)
            db.execute("INSERT OR REPLACE INTO market_snapshot_meta VALUES (?,?)",
                       (WORLD, json.dumps(meta, allow_nan=False)))
            guard()
        return SnapshotGeneration(meta, rows, archive_published)

    def adopt(self,generation):
        if generation.meta is not None:
            self.meta,self.rows=generation.meta,generation.rows
        if generation.archive_published is not None:
            self.archive_published = generation.archive_published

    def lookup(self, item):
        """Return priced/no-sales/missing/variant-mismatch/unit-mismatch."""
        if item is None:return LookupResult(None, 'unidentified')
        row = self.rows.get(item.game_id)
        if not row:return LookupResult(None, 'missing')
        if not item_name_matches(item, row['name']):return LookupResult(None, 'variant-mismatch')
        if row['unit'] not in ('item','set') or (row['unit'] == 'set') != item.per_set:
            return LookupResult(None, 'unit-mismatch')
        quote = Quote(**row["quote"])
        return LookupResult(quote if quote.price is not None else None,
                            'priced' if quote.price is not None else 'no-sales')

    def quote(self, item):
        return self.lookup(item).quote
