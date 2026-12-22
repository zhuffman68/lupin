"""Expiry deadlines and queued market updates using only isolated local fixtures."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from price_lens.annotations import AnnotationWindow
from price_lens.data import Cache
from price_lens.domain import Item, Quote
from price_lens.market_archive import ARCHIVE_BACKUP_URL, ARCHIVE_URL, DAY
from price_lens.price_status import reference_status
from price_lens.service import PriceService
from price_lens.snapshot import MAX_REFERENCE_AGE, SnapshotStore
from price_lens.snapshot_updater import LIVE_INTERVAL, MANUAL_COOLDOWN, SnapshotUpdater, next_archive_check
from test_market_movers import archive_feed
from test_snapshot import document, iso


class MarketDeadlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = SnapshotStore(Cache(Path(folder.name)/'prices.sqlite'))
        self.updater = SnapshotUpdater(self.store)
        self.addCleanup(self.updater.storage.pool.shutdown, wait=True)
        self.addCleanup(self.updater.close)
        self.now = 2_000_000_000
        self.enterContext(patch('price_lens.snapshot_updater.time.time', side_effect=lambda: self.now))
        self.fetch = self.enterContext(patch.object(self.updater.fetcher, 'start'))
        self.item = Item(4010000, 'Bronze Ore')

    def until(self, predicate):
        deadline = time.monotonic() + 3
        while not predicate() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(.001)
        self.assertTrue(predicate())

    def test_launch_refreshes_current_prices_and_preserves_daily_history(self):
        older, latest = document(self.now - DAY), document(self.now - 3600)
        current = document(self.now)
        current['items'][0]['price'] = 150
        self.fetch.side_effect = lambda: self.updater.fetcher.ready.emit(current)
        with patch('price_lens.snapshot_updater.get_bytes', return_value=archive_feed(older, latest)) as get:
            self.updater.set_enabled(True)
            self.until(lambda: self.store.archive_published is not None and not self.updater.busy)
        get.assert_called_once_with(ARCHIVE_URL)
        self.fetch.assert_called_once_with()
        self.assertEqual(self.updater.timer.interval(), (next_archive_check(self.now) - self.now) * 1000)
        self.assertEqual(self.updater.live_timer.interval(), 30 * 60 * 1000)
        self.assertEqual(self.store.quote(self.item).price, 150)
        self.assertEqual(self.store.archive_published, self.now - 3660)
        self.assertEqual(self.store.quote(self.item).observed_at, self.now - 120)
        self.assertFalse(self.updater.can_refresh())

    def test_failed_live_check_keeps_warning_and_can_seed_from_backup_archive(self):
        missing = HTTPError(ARCHIVE_URL, 404, 'not found', None, BytesIO())
        self.fetch.side_effect = lambda: self.updater.fetcher.failed.emit('Market unavailable')
        with patch('price_lens.snapshot_updater.get_bytes', side_effect=[missing, archive_feed(document(self.now))]) as get:
            self.updater.set_enabled(True)
            self.until(lambda: self.store.archive_published is not None and not self.updater.busy)
        self.assertEqual([call.args[0] for call in get.call_args_list], [ARCHIVE_URL, ARCHIVE_BACKUP_URL])
        self.assertIn('Market unavailable', self.updater.summary())
        self.assertEqual(self.store.quote(self.item).price, 100)
        self.fetch.assert_called_once_with()

    def test_both_sources_failing_keep_snapshot_and_independent_deadlines(self):
        self.store.save(document(self.now), self.now)
        initial = self.store.quote(self.item)
        self.fetch.side_effect = lambda: self.updater.fetcher.failed.emit('Live check failed')
        with patch('price_lens.snapshot_updater.get_bytes', side_effect=TimeoutError) as get:
            self.updater.set_enabled(True)
            self.until(lambda: get.called and self.fetch.called and not self.updater.busy)
        self.assertEqual(self.store.quote(self.item), initial)
        self.assertIn('Live check failed', self.updater.summary())
        self.assertEqual(self.updater.timer.interval(), (next_archive_check(self.now) - self.now) * 1000)
        self.assertEqual(self.updater.live_timer.interval(), LIVE_INTERVAL * 1000)
        self.fetch.assert_called_once_with()
        self.updater.live_timer.timeout.emit()
        self.assertEqual(self.fetch.call_count, 2)

    def test_archive_overlap_queues_one_live_check_and_disable_cancels_it(self):
        self.updater.set_enabled(True)
        self.updater.live_timer.stop()
        self.updater.timer.stop()
        release = threading.Event()
        def archive(_):
            release.wait(2)
            return archive_feed(document(self.now))
        with patch('price_lens.snapshot_updater.get_bytes', side_effect=archive):
            self.updater.check_archive()
            self.updater.check_live()
            self.updater.check_live()
            self.assertFalse(self.updater.refresh())
            self.fetch.assert_not_called()
            release.set()
            self.until(lambda: self.fetch.called)
            self.fetch.assert_called_once_with()
            self.updater.check_archive()
            self.updater.set_enabled(False)
            self.updater.fetcher.ready.emit(document(self.now))
            self.assertFalse(self.updater.busy)
            self.assertFalse(self.updater.live_timer.isActive())
            self.assertFalse(self.updater.timer.isActive())
            self.assertIsNone(self.updater._pending)

    def test_timer_refresh_updates_existing_prices_and_rejects_rollback(self):
        self.updater.set_enabled(True)
        self.updater.timer.stop()
        self.until(lambda: self.fetch.called)
        first = document(self.now)
        self.updater.fetcher.ready.emit(first)
        self.until(lambda: not self.updater.busy)
        self.now += LIVE_INTERVAL
        self.updater.live_timer.timeout.emit()
        self.updater.check_live()
        self.assertEqual(self.fetch.call_count, 2)
        replacement = document(self.now)
        replacement['items'][0]['price'] = 200
        self.updater.fetcher.ready.emit(replacement)
        self.until(lambda: not self.updater.busy)
        current = self.store.quote(self.item)
        self.assertEqual(current.price, 200)
        self.updater.live_timer.timeout.emit()
        self.updater.fetcher.ready.emit(first)
        self.until(lambda: not self.updater.busy)
        self.assertEqual(self.store.quote(self.item), current)
        self.assertIn('Saved prices', self.updater.error)
        self.assertTrue(self.updater.live_timer.isActive())

    def test_manual_check_resets_the_actual_automatic_timer(self):
        self.updater.set_enabled(True)
        self.updater.timer.stop()
        self.updater.live_timer.start(1)
        self.assertTrue(self.updater.refresh())
        self.updater.fetcher.ready.emit(document(self.now))
        self.until(lambda: not self.updater.busy)
        self.assertGreater(self.updater.live_timer.remainingTime(), (LIVE_INTERVAL-5)*1000)
        self.updater.live_timer.start(1)
        self.until(lambda: self.fetch.call_count == 2)
        self.assertEqual(self.updater.operation, 'automatic')
        self.assertFalse(self.updater.refresh())
        self.assertEqual(self.updater.live_timer.interval(), LIVE_INTERVAL*1000)

    def test_deliberate_refresh_is_coalesced_and_has_a_cooldown(self):
        self.updater.set_enabled(True)
        self.updater.timer.stop()
        self.assertTrue(self.updater.refresh())
        self.assertEqual(self.updater.live_timer.interval(), LIVE_INTERVAL * 1000)
        self.assertFalse(self.updater.refresh())
        self.assertEqual(self.updater.cooldown_timer.interval(), MANUAL_COOLDOWN * 1000)
        self.updater.accept(document(self.now))
        self.until(lambda: not self.updater.busy)
        self.assertFalse(self.updater.refresh())
        self.assertTrue(self.store.quote(self.item).fresh(self.now))
        self.assertIsNone(self.store.archive_published)
        self.fetch.assert_called_once_with()

    def test_status_reports_accepted_check_and_publication_times_separately(self):
        old = document(self.now - 21*60)
        self.store.save(old,self.now - 120)
        self.assertEqual(self.updater.summary(),'Checked 2m ago · Published 22m ago')
        self.store.save(old,self.now)
        self.assertEqual(self.updater.summary(),'Checked 0s ago · Published 22m ago')
        self.now += 60
        self.updater.enabled = True
        self.updater.operation = 'automatic'
        self.updater.failed('Saved prices kept')
        self.assertEqual(self.updater.summary(),'Checked 1m ago · Published 23m ago\nSaved prices kept')
        self.now += MAX_REFERENCE_AGE
        self.assertIn('source publication is old',self.updater.summary())

    def test_status_distinguishes_old_publication_from_an_overdue_check(self):
        quote = Quote(4010000, 100, self.now, self.now-120, 9, 'MesoWatch', '', '24h',
                      published_at=self.now-3601)
        self.assertIn('source snapshot old', reference_status(quote, '', self.now, 3600))
        self.assertIn('refreshing', reference_status(quote, 'refreshing', self.now, 3600))
        self.assertIn('retry later', reference_status(quote, 'retry', self.now, 3600))
        overdue = replace(quote, fetched_at=self.now-901, published_at=self.now-961)
        self.assertIn('refresh needed', reference_status(overdue, '', self.now, 900))


class MarketRefreshPropagationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cls.app = QApplication.instance() or QApplication([])

    def test_same_price_expired_to_fresh_reaches_the_actual_annotation_without_input(self):
        # Reuse the established isolated UI fixture, replacing its fake price
        # service and drawing receiver. No subprocess or network is started.
        import test_ui_context as ui_fixtures
        fixture = ui_fixtures.ContextUiTests()
        fixture.app = self.app
        self.addCleanup(fixture.doCleanups)
        self.enterContext(patch.object(PriceService, 'start'))
        fetch = self.enterContext(patch('price_lens.snapshot_updater.SnapshotFetcher.start'))
        self.enterContext(patch('price_lens.data.get_json', side_effect=AssertionError('No price HTTP calls')))
        self.enterContext(patch('price_lens.annotations.QCursor.pos', return_value=QPoint(340, 240)))

        class ReceivingOverlay(ui_fixtures.FakeOverlay):
            def __init__(self, root, parent=None):
                super().__init__(root, parent)
                self.receiver = AnnotationWindow(start_listener=False)

            def update(self, geometry, rows, hover_enabled=False):
                super().update(geometry, rows, hover_enabled)
                self.receiver.read_command(json.dumps(dict(geometry=geometry, rows=rows,
                    hover_enabled=hover_enabled, reduce_motion=getattr(self, 'reduce_motion', False))))
                self.receiver.pointer_timer.stop()

            def close(self):
                self.receiver.pointer_timer.stop()
                self.receiver.watchdog.stop()
                self.receiver.close()
                self.receiver.deleteLater()

        def isolated_service(path, parent=None):
            return PriceService(Path(fixture.exp_directory.name)/'market.sqlite', parent)

        with patch.object(ui_fixtures, 'FakeService', isolated_service), \
                patch.object(ui_fixtures, 'FakeOverlay', ReceivingOverlay):
            fixture.setUp()
        self.addCleanup(fixture.tearDown)
        window = fixture.window
        window.timer.stop()
        service = window.service
        now = time.time()

        def hat_document(at):
            doc = document(at)
            doc['items'][0].update(id='basil:00000001', name='Example Hat')
            return doc

        service.snapshot.save(hat_document(now-MAX_REFERENCE_AGE), now-MAX_REFERENCE_AGE)
        window.on_reading(fixture.reading(shop_hover=True))
        receiver = window.overlay.receiver
        active = receiver.rows[0]
        key, content, color = active['key'], deepcopy(active['content_id']), active['color']
        self.assertIn('source snapshot old', active['text'])
        rows, pointer, sequence = deepcopy(window.rows), window.reader.pointer, window.reader.image_sequence
        states = []
        service.state_changed.connect(lambda: states.append(True), Qt.ConnectionType.QueuedConnection)
        service.set_snapshot_enabled(True)
        service.snapshot_updater.timer.stop()
        window.update_price_status()
        window.search_panel.market_refresh.click()
        for _ in range(4):
            self.app.processEvents()
        self.assertTrue(service.snapshot_updater.busy)
        self.assertIn('refreshing', active['text'])
        self.assertEqual(fetch.call_count, 1)
        before = len(states)
        service.snapshot_updater.accept(hat_document(now))
        self.assertEqual(len(states), before)  # Production state callbacks are queued.
        deadline=time.monotonic()+3
        while len(states)==before and time.monotonic()<deadline:
            self.app.processEvents();time.sleep(.001)
        self.assertGreater(len(states), before)
        self.assertEqual(window.quote_generation, service.snapshot.meta['checked_at'])
        self.assertIs(receiver.rows[0], active)
        self.assertEqual((active['key'], active['content_id']), (key, content))
        self.assertNotIn('refresh needed', active['text'])
        self.assertNotIn('refreshing', active['text'])
        self.assertNotIn('source snapshot old', active['text'])
        self.assertNotEqual(active['color'], color)
        self.assertEqual(service.delivered[1].price, 100)
        self.assertTrue(service.delivered[1].fresh(time.time(), window.ttl))
        self.assertEqual((window.rows, window.reader.pointer, window.reader.image_sequence), (rows, pointer, sequence))
        self.assertEqual((fetch.call_count, window.reader.starts), (1, 0))
