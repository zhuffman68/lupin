"""Bulk market scheduling: no individual lookups, including missing/expired items."""
import os,time,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from price_lens.domain import Item,compare
from price_lens.service import PriceService
from price_lens.snapshot import MAX_REFERENCE_AGE
from test_market_movers import archive_feed
from test_snapshot import document


class PriceSchedulingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.service=PriceService(Path(self.directory.name)/'prices.sqlite')
        self.now=time.time();self.item=Item(4010000,'Bronze Ore');self.service.snapshot.save(document(self.now),self.now)
    def tearDown(self):
        self.service.close();self.service.wait_closed();self.app.processEvents();self.directory.cleanup()
    def until(self,condition):
        end=time.monotonic()+3
        while not condition() and time.monotonic()<end:self.app.processEvents();time.sleep(.001)
        self.assertTrue(condition())

    def test_launch_and_daily_check_share_one_live_read_across_all_observations(self):
        data = archive_feed(document(self.now))
        with patch('price_lens.service.load_catalog',return_value=object()), \
                patch('price_lens.snapshot_updater.SnapshotFetcher.start') as browser, \
                patch('price_lens.snapshot_updater.get_bytes', return_value=data) as archive, \
                patch('price_lens.data.get_json',side_effect=AssertionError('Individual HTTP call')):
            self.service.refresh_snapshot=True;self.service.start()
            updater = self.service.snapshot_updater
            self.until(lambda: browser.called)
            updater.fetcher.ready.emit(document(self.now))
            self.until(lambda:self.service.snapshot.archive_published is not None)
            for _ in range(500):self.service.observe([self.item,Item(9999999,'Missing item')])
            self.assertEqual(archive.call_count,1)
            self.assertEqual(self.service.delivered[self.item.game_id].price,100)
            self.assertIsNone(self.service.delivered[9999999].price)
            self.until(lambda:not self.service.snapshot_updater.busy)
            self.service.snapshot_updater.timer.timeout.emit()
            self.until(lambda:not self.service.snapshot_updater.busy)
            self.assertEqual(archive.call_count,2)
            browser.assert_called_once_with()
            updater.manual_after = 0
            self.assertTrue(self.service.refresh_market())
            self.assertFalse(self.service.refresh_market())
            self.assertEqual(browser.call_count, 2)

    def test_where_seen_resumes_immediately_when_only_archive_work_remains(self):
        from PySide6.QtCore import QObject
        owner=QObject()
        self.service.set_snapshot_enabled(True)
        updater=self.service.snapshot_updater
        updater.timer.stop();updater.live_timer.stop()
        listings=self.service.listings
        with patch.object(updater.fetcher,'start'),patch.object(listings.fetcher,'start') as item_fetch:
            updater.check_live()
            listings.set_interest(owner,self.item)
            self.until(lambda:listings.waiting_for_market)
            item_fetch.assert_not_called()
            with patch('price_lens.snapshot_updater.get_bytes',return_value=archive_feed(document(self.now))):
                updater.check_archive()
                updater.fetcher.failed.emit('offline')
                item_fetch.assert_called_once_with()
                self.assertEqual(updater.operation,'archive')
                self.until(lambda:not updater.busy)
                item_fetch.assert_called_once_with()

    def test_expired_prices_cannot_gain_freshness_from_repeated_views(self):
        quote=self.service.cached(self.item)
        with patch('price_lens.data.get_json',side_effect=AssertionError('Individual HTTP call')):
            for _ in range(500):self.service.observe([self.item])
        shown=self.service.delivered[self.item.game_id]
        self.assertEqual(shown.fetched_at,quote.fetched_at)
        self.assertFalse(shown.cache_valid(self.now+MAX_REFERENCE_AGE,900))
        self.assertEqual(compare(self.item,1,10,shown,self.now+MAX_REFERENCE_AGE,900).tone,'muted')

    def test_manual_search_and_saved_watch_references_share_the_snapshot(self):
        with patch('price_lens.data.get_json',side_effect=AssertionError('Individual HTTP call')):
            self.service.set_manual(self.item);self.service.clear_visible()
            self.assertEqual(self.service.delivered[self.item.game_id],self.service.cached(self.item))
            self.service.set_manual(None)

    def test_exact_missing_sibling_demand_does_not_substitute_the_priced_name(self):
        sibling=Item(4010001,'Bronze Ore')
        with patch('price_lens.data.get_json',side_effect=AssertionError('Individual HTTP call')):
            self.service.set_manual(sibling)
            self.assertIsNone(self.service.delivered[sibling.game_id].price)
            self.assertNotIn(self.item.game_id,self.service.delivered)
            self.service.set_manual(self.item)
        self.assertEqual(self.service.delivered[self.item.game_id].price,100)
        self.assertIsNone(self.service.delivered[sibling.game_id].price)

    def test_catalog_transient_failure_retries_once_then_stops_until_manual_retry(self):
        self.service.catalog_retry_timer.setInterval(1)
        errors=[]
        self.service.error.connect(lambda identity,message:errors.append((identity,message)))
        with patch('price_lens.service.load_catalog',side_effect=TimeoutError('temporary')) as fetch:
            self.service.start()
            self.until(lambda:len(errors)==2)
            for _ in range(100):self.app.processEvents();self.service.observe([])
            self.assertEqual(fetch.call_count,2)
            self.assertFalse(self.service.catalog_retry_timer.isActive())
            self.service.start()
            self.until(lambda:len(errors)==4)
            self.assertEqual(fetch.call_count,4)

    def test_catalog_retry_can_recover_and_format_errors_are_not_retried(self):
        self.service.catalog_retry_timer.setInterval(1)
        ready=[]
        self.service.catalog_ready.connect(ready.append)
        catalog=object()
        with patch('price_lens.service.load_catalog',side_effect=[TimeoutError('temporary'),catalog]) as fetch:
            self.service.start();self.until(lambda:bool(ready))
            self.assertIs(ready[0],catalog)
            self.assertEqual(fetch.call_count,2)
        errors=[];self.service.error.connect(lambda *_:errors.append(True))
        with patch('price_lens.service.load_catalog',side_effect=ValueError('changed format')) as fetch:
            self.service.start();self.until(lambda:bool(errors))
            self.assertFalse(self.service.catalog_retry_timer.isActive())
            self.assertEqual(fetch.call_count,1)
