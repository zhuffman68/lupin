"""Progress, deadline, cancellation and map cache checks with no site access."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import sys
import time
import unittest
from unittest.mock import patch

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from price_lens.data import Cache
from price_lens.listing_service import ListingService
from price_lens.listing_fetcher import ListingFetcher
from price_lens.market_listings import provider_id
from price_lens.shop_detail import parse_seller
import test_market_listings as cases
from test_shop_detail import seller_document

ITEM = cases.ITEM


def prefix(now, count, total=160):
    return dict(cases.page_document(now, count), expectedCount=total)


class ProgressTests(cases.ListingTestCase):
    def test_growth_is_validated_and_only_final_reaches_disk(self):
        self.load()
        for size in (30, 70, 110):
            self.service._preview(prefix(self.now,size))
            partial=self.service.preview_for(ITEM)
            self.assertEqual((len(partial.rows),partial.expected_count),(size,160))
            self.assertTrue(partial.more)
            self.assertIsNone(self.cache.get('market-listings',provider_id(ITEM)))
        for bad in (prefix(self.now,60),prefix(self.now,130,130),prefix(self.now,130,8193),
                    dict(prefix(self.now,130),id='basil:00000001'),prefix(self.now-60,130)):
            self.service._preview(bad)
            self.assertIs(self.service.preview_for(ITEM),partial)
        self.accept(cases.page_document(self.now,160))
        self.assertIsNone(self.service.preview_for(ITEM))
        self.assertEqual(len(self.cache.get('market-listings',provider_id(ITEM))['document']['listings']),160)

    def test_no_cancellation_for_a_panel_reclaiming_the_same_item(self):
        self.load()
        self.service.set_interest(self.owner,None)
        other=QObject()
        self.service.set_interest(other,ITEM)
        self.service._cancel_obsolete()
        self.assertFalse(getattr(self.fetcher,'stopped',False))
        self.assertEqual(len(self.fetcher.requests),1)

    def test_superseded_fetch_does_not_set_failure_cooldown(self):
        self.load()
        self.service._preview(prefix(self.now,5))
        self.service.request_shop(self.owner,'Seller0')
        self.service.set_interest(self.owner,replace(ITEM,game_id=1082001))
        self.until(lambda:len(self.fetcher.requests)==2)
        self.assertTrue(self.fetcher.stopped)
        self.assertTrue(self.shop_fetcher.stopped)
        self.assertIsNone(self.service.preview_for(ITEM))
        self.assertIsNone(self.cache.get('market-listings',provider_id(ITEM)))
        self.assertIsNone(self.service.shop_for('Seller0'))

    def test_map_superseded_by_new_click_keeps_only_latest_demand(self):
        self.load()
        self.accept(cases.page_document(self.now,4))
        for name in ('Seller0','Seller1','Seller2'):
            self.service.request_shop(self.owner,name)
        self.until(lambda:self.service.shop_fetching=='Seller2')
        self.assertEqual(self.shop_fetcher.requests,['Seller0','Seller2'])
        self.assertTrue(self.shop_fetcher.stopped)
        self.assertIsNone(self.service.shop_for('Seller0'))

    def test_cached_image_has_no_authority_over_seller_or_pin(self):
        self.load()
        self.accept(cases.page_document(self.now,4))
        self.service.request_shop(self.owner,'Seller0')
        self.shop_fetcher.ready.emit(seller_document())
        original=self.service.shop_for('Seller0')
        self.service.request_shop(self.owner,'Seller1')
        self.assertEqual(self.shop_fetcher.cached_rooms,(7,))
        data=seller_document('Seller1',map=dict(id=80002007,cached=True,x=.19,y=.71))
        self.assertIsNone(parse_seller(data,'Seller1',self.now).pin)
        self.shop_fetcher.ready.emit(data)
        report=self.service.shop_for('Seller1')
        self.assertIs(report.pin[0],original.pin[0])
        self.assertEqual(report.pin[1:],(.19,.71))
        for changes in (dict(x=1.5),dict(id=80002008),dict(jpeg='x')):
            invalid=dict(data,map=dict(data['map'],**changes))
            self.assertIsNone(parse_seller(invalid,'Seller1',self.now,rooms=self.service.rooms).pin)

    def test_saved_complete_listing_stays_visible_on_partial_failure(self):
        self.load()
        self.accept(cases.page_document(self.now,6))
        saved=self.service.state(ITEM).snapshot
        self.now+=31
        self.assertTrue(self.service.request_refresh(self.owner))
        self.service._preview(prefix(self.now,30))
        self.assertIsNone(self.service.preview_for(ITEM))
        self.assertEqual(self.fetcher.row_count,30)
        self.fetcher.failure_kind='timeout'
        self.fetcher.failed.emit('test')
        self.until(lambda:not self.service.loading(ITEM))
        self.assertIs(self.service.state(ITEM).snapshot,saved)
        self.assertIsNone(self.service.preview_for(ITEM))


class PartialPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases.ListingWidgetTests.setUpClass()

    def test_real_pipe_timeout_keeps_two_verified_batches_and_private_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            cache=Cache(Path(directory)/'prices.sqlite')
            service=ListingService(cache)
            owner=QObject()
            fetch=service.fetcher
            now=time.time()
            packets=b''.join(json.dumps({'preview':prefix(now,count)},separators=(',',':')).encode()+b'\n'
                              for count in (1,3))
            def command():
                fetch._reset_progress()
                return [sys.executable,'-B','-u','-c',
                        f'import time,sys;sys.stdout.buffer.write({packets!r});time.sleep(8)']
            try:
                with patch.object(fetch,'command',side_effect=command):
                    service.set_interest(owner,ITEM)
                    end=time.monotonic()+4
                    forced=False
                    while time.monotonic()<end and not (service.state(ITEM) and service.state(ITEM).error):
                        QApplication.processEvents()
                        if not forced and fetch.row_count==3:
                            forced=True
                            fetch.deadline.start(20)
                        time.sleep(.003)
                    self.assertTrue(forced)
                    self.assertEqual(service.state(ITEM).error,'timeout')
                    self.assertEqual(len(service.preview_for(ITEM).rows),3)
                    self.assertIsNone(service.state(ITEM).snapshot)
                    log=(Path(directory)/'listing-last-error.json').read_text()
                    self.assertNotIn('Seller0',log)
                    self.assertNotIn(ITEM.name,log)
                    self.assertEqual(json.loads(log)['verified_rows'],3)
            finally:
                service.close()
                service.wait_closed()

    def test_timeout_holds_verified_rows_and_retry_replaces_them(self):
        c=cases.ListingWidgetTests()
        c.setUp()
        self.addCleanup(c.tearDown)
        c.tabs.setCurrentWidget(c.panel)
        c.until(lambda:bool(c.fetcher.requests))
        c.service._preview(prefix(c.now,30))
        c.service._preview(prefix(c.now,70))
        self.assertEqual(len(c.panel.rows),70)
        self.assertIn('70 of 160',c.panel.note.text())
        c.fetcher.failure_kind='timeout'
        c.fetcher.failed.emit('test')
        c.until(lambda:not c.service.loading(ITEM))
        self.assertIn('incomplete',c.panel.note.text())
        self.assertEqual(c.panel.status.text(),'Timed out')
        self.assertIn('Retry',c.panel.status.toolTip())
        self.assertEqual(len(c.panel.rows),70)
        self.assertIsNone(c.cache.get('market-listings',provider_id(ITEM))['document'])
        self.assertFalse(c.service.request_refresh(c.panel))
        c.now+=31
        self.assertTrue(c.service.request_refresh(c.panel))
        c.accept(cases.page_document(c.now,160))
        self.assertEqual(len(c.panel.rows),160)
        self.assertNotIn('incomplete',c.panel.note.text())
        self.assertFalse(c.panel.partial)


class ProgressTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.f=ListingFetcher(self.path/'view')
        self.f.identity=provider_id(ITEM)
        self.addCleanup(self.f.close)
        self.clock=1234.0
        self.enterContext(patch('price_lens.listing_fetcher.time.monotonic',side_effect=lambda:self.clock))
        self.f.command()
        self.f.active=True

    def test_repeated_batches_and_final_share_a_single_read(self):
        batches=[]
        self.f.preview.connect(batches.append)
        lines=[{'stage':'item'},{'preview':{'n':1}},{'preview':{'n':2}},{'done':True}]
        packet=b''.join(json.dumps(v,separators=(',',':')).encode()+b'\n' for v in lines)
        self.f._consume(packet[:8])
        self.f._consume(packet[8:])
        self.assertEqual(batches,[{'n':1},{'n':2}])
        self.assertEqual(json.loads(self.f.output),{'done':True})

    def test_only_new_rows_extend_progress_beyond_thirty_seconds_with_a_hard_limit(self):
        self.assertEqual(self.f.deadline.interval(),10000)
        self.f._consume(b'{"stage":"item"}\n')
        self.assertEqual(self.f.deadline.interval(),10000)
        for offset, rows in [(8,30),(16,70),(24,110),(29,150),(40,190),(52,230)]:
            self.clock=1234+offset
            self.f.progress(rows)
            self.assertEqual(self.f.deadline.interval(),min(15,60-offset)*1000)
        self.clock+=5
        with patch.object(self.f,'_extend') as extend:
            self.f.progress(230)
            self.f.progress(190)
            self.f._consume(b'{"stage":"table"}\n')
            extend.assert_not_called()
        self.assertEqual(self.f.milestones['last_growth'],52000)
        self.f.progress(270)
        self.assertEqual(self.f.deadline.interval(),3000)
        self.f._timeout()
        record=json.loads((self.path/'listing-last-error.json').read_text())
        self.assertEqual(record['elapsed_ms'],57000)
        self.assertEqual(record['verified_rows'],270)
        self.assertEqual(record['milestones_ms']['first_rows'],8000)
        self.assertNotIn(self.f.identity,json.dumps(record))

    def test_cached_room_flags_are_fixed_width_and_exclude_seller_data(self):
        self.f.seller='Seller1'
        self.f.cached_rooms=(7,16)
        command=self.f.command()
        self.assertEqual(command[-6:-4],['--listing-item',provider_id(ITEM)])
        self.assertEqual(command[-4:],['--cached-rooms','00000010000000010000','--shop-seller','Seller1'])
        self.f._consume(b'{"stage":"marker"}\n')
        self.f._timeout()
        self.assertIn('marker',self.f.last_failure['milestones_ms'])
        self.assertNotIn('Seller1',json.dumps(self.f.last_failure))
