from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from price_lens.data import Cache
from price_lens.domain import Catalog, Item, WORLD
from price_lens.market_archive import DAY, decode_archive, encode_archive, read_reference_days, utc_day
from price_lens.market_movers import PERIODS, read_movers
from price_lens.snapshot import SnapshotStore
from price_lens.market_archive import prepare_daily


def iso(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def publication(published, prices, *, sales=10, **overrides):
    return {
        'market': WORLD,
        'version': 2,
        'preview': False,
        'kind': 'list',
        'generated_at': iso(published),
        'items': [
            {
                'id': f'basil:{identity:08}',
                'name': name,
                'price': price,
                'priceBasis': '24h',
                'priceSales': sales,
                'unitBasis': 'item',
                'lastSold': iso(published - 60),
                'lowData': False,
                **(changes[0] if changes else {}),
            }
            for identity, name, price, *changes in prices
        ],
        **overrides,
    }


def archive_feed(*documents):
    archive = None
    for document in documents:
        stamp = datetime.fromisoformat(document['generated_at']).timestamp()
        packed = prepare_daily(document, archive, utc_day(stamp), stamp + 60)
        archive = decode_archive(packed, stamp + 60)
    return packed


class MarketMoversTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cache = Cache(Path(directory.name) / 'prices.sqlite')
        self.store = SnapshotStore(self.cache)
        self.now = 1_800_000_000
        self.publications = []

    def save(self, stamp, rows):
        self.publications.append(publication(stamp, rows, sales=20))
        self.store.adopt(self.store.prepare_archive(archive_feed(*self.publications), stamp + 60))

    def report(self, catalog):
        return read_movers(self.cache, self.store.archive_published, catalog)

    def test_rankings_use_matching_dates_units_names_and_sufficient_24_hour_sales(self):
        day, week = PERIODS
        names = ['Example Cape', 'Example Shield', 'Example Potion', 'Example Hat',
                 'Example Ore', 'Example Scroll', 'Example Glove', 'Example Earring',
                 'Example Ring', 'Example Overall']
        catalog = Catalog({'items': [{'id': i, 'name': name} for i, name in enumerate(names, 1)]})
        baseline = [(i, name, 100_000) for i, name in enumerate(names, 1)]
        self.save(self.now - week, [(1, names[0], 200_000), (2, names[1], 50_000), *baseline[2:]])
        self.save(self.now - day, [
            *baseline[:3],
            (4, names[3], 100_000, {'priceSales': 14}),
            (5, names[4], 100_000, {'unitBasis': 'set'}),
            (6, 'Different Scroll', 100_000),
            *baseline[6:],
        ])
        self.save(self.now, [
            (1, names[0], 180_000, {'priceSales': 15}),
            (2, names[1], 80_000),
            (3, names[2], 220_000),
            (4, names[3], 300_000),
            (5, names[4], 400_000),
            (6, names[5], 450_000),
            (7, names[6], 500_000, {'priceBasis': 'last10'}),
            (8, names[7], 550_000, {'lastSold': iso(self.now - day - 1)}),
            (9, names[8], 600_000, {'scrolledOnly': True}),
            baseline[9],
        ])
        daily, weekly = self.report(catalog).windows.values()
        self.assertEqual(daily.baseline_at, self.now - day)
        self.assertEqual(daily.compared, 4)
        self.assertEqual([move.item.game_id for move in daily.gainers], [3, 1])
        self.assertEqual([move.item.game_id for move in daily.decliners], [2])
        self.assertEqual((daily.gainers[1].change, daily.gainers[1].percent, daily.gainers[1].sales),
                         (80_000, 80, 15))
        self.assertEqual(weekly.baseline_at, self.now - week)
        self.assertEqual(weekly.decliners[0].item.game_id, 1)

    def test_mover_cutoffs_are_inclusive_in_both_directions_and_periods(self):
        items = [Item(i, f'Item {i}') for i in range(1, 7)]
        changes = (5_000, -5_000, 4_999, -4_999, 60_000, -60_000)
        baseline = [(item.game_id, item.name, 100_000, {'priceSales': 14 if item.game_id == 5 else 15})
                    for item in items]
        current = [(item.game_id, item.name, 100_000 + change, {'priceSales': 14 if item.game_id == 6 else 15})
                   for item, change in zip(items, changes)]
        day, week = PERIODS
        self.save(self.now - week, baseline)
        self.save(self.now - day, baseline)
        self.save(self.now, current)
        for window in self.report(Catalog.from_items(items)).windows.values():
            self.assertEqual(window.compared, 4)
            self.assertEqual([move.item.game_id for move in window.gainers], [1])
            self.assertEqual([move.item.game_id for move in window.decliners], [2])

    def test_live_refresh_preserves_shared_dates_and_latest_archive_cannot_replace_it(self):
        day = PERIODS[0]
        item = Item(1, 'Example Cape')
        self.store.save(publication(self.now + 60, [(1, item.name, 125_000)]), self.now + 120)
        self.assertIsNone(self.store.archive_published)
        self.save(self.now - day, [(1, item.name, 80_000)])
        self.save(self.now, [(1, item.name, 100_000)])
        self.store = SnapshotStore(self.cache)
        self.assertEqual((self.store.quote(item).price, self.store.quote(item).published_at), (125_000, self.now + 60))
        catalog = Catalog.from_items([item])
        report = self.report(catalog)
        self.assertEqual((report.published_at, report.earliest_at), (self.now, self.now - day))
        self.assertEqual(report.windows[day].gainers[0].percent, 25)
        history = read_reference_days(self.cache, self.store.archive_published, item)
        self.assertEqual([point.median for point in history], [80_000, 100_000])

    def test_shared_dates_are_bounded_and_gaps_remain_explicit(self):
        day, week = PERIODS
        entries = [(1, 'Example Cape', 100)]
        self.save(self.now - 30 * day, entries)
        self.save(self.now - 2 * day, entries)
        self.save(self.now, entries)
        catalog = Catalog({'items': [{'id': 1, 'name': 'Example Cape'}]})
        report = self.report(catalog)
        self.assertEqual(report.earliest_at, self.now - 2 * day)
        self.assertIsNone(report.windows[day].baseline_at)
        self.assertIsNone(report.windows[week].baseline_at)

    def test_duplicate_dates_and_mismatched_latest_prices_preserve_the_last_good_archive(self):
        item = Item(1, 'Example Cape')
        original = archive_feed(publication(self.now, [(1, item.name, 100)]))
        self.store.adopt(self.store.prepare_archive(original, self.now + 60))
        record = decode_archive(original, self.now + 60)
        repeated = encode_archive(record.latest, record.days * 2)
        with self.assertRaisesRegex(ValueError, 'duplicate archive date'):
            self.store.prepare_archive(repeated, self.now + 60)
        record.latest['items'][0]['price'] = 999
        mismatched = encode_archive(record.latest, record.days)
        with self.assertRaisesRegex(ValueError, 'archive samples disagree'):
            self.store.prepare_archive(mismatched, self.now + 60)
        self.assertEqual(SnapshotStore(self.cache).quote(item).price, 100)

    def test_archive_keeps_public_quote_fields_and_rejects_a_stale_source_day(self):
        source = publication(self.now, [(1, 'Example Cape', 100, {'priceSales': 1, 'private': 'discard'})], private='discard')
        packed = archive_feed(source)
        record = decode_archive(packed, self.now + 60)
        self.assertEqual(record.days[0].samples['1'][-1], 1)
        self.assertNotIn('private', record.latest)
        self.assertNotIn('private', record.latest['items'][0])
        with self.assertRaisesRegex(ValueError, 'collection date'):
            prepare_daily(source, record, utc_day(self.now) + 1, self.now + DAY)
