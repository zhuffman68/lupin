"""Local seller cards, positional safeguards and progressive IPC tests."""
import base64
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from price_lens.domain import WORLD
from price_lens.listing_service import ListingFetcher
from price_lens.market_listings import LISTING_TTL, parse_listings, provider_id
from price_lens.platform_paths import market_binary
from price_lens.shop_detail import parse_seller, seller_key
import test_market_listings as cases

ITEM = cases.ITEM


def seller_document(seller='Seller0', **changes):
    image = QImage(260, 105, QImage.Format.Format_RGB32)
    image.fill(QColor('#526783'))
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, 'JPG')
    result = dict(kind='shop', v=1, market=WORLD, seller=seller, channel=3, room=7, age=60,
                  map=dict(id=80002007, x=.4, y=.6, jpeg=base64.b64encode(buffer.data()).decode()))
    return dict(result, **changes)


class ShopDetailTests(unittest.TestCase):
    now = 100000

    def setUp(self):
        self.row = parse_listings(cases.page_document(self.now, 1), ITEM, self.now).rows[0]
        self.doc = seller_document()
        self.report = parse_seller(self.doc, self.row.seller, self.now)

    def test_shop_needs_same_world_and_verified_seller(self):
        for name in ('', 'Seller 1', 'Seller not confirmed', 'x?bad=1', 'a'*21, 'a\n', None):
            self.assertIsNone(seller_key(name))
        for change in (dict(market='Zenith'),dict(seller='Other'),dict(v=2),dict(kind='item')):
            with self.assertRaises(ValueError):
                parse_seller(dict(self.doc, **change), self.row.seller, self.now)

    def test_position_depends_on_location_and_freshness_independent_of_stock(self):
        self.assertFalse(self.report.warning(self.row, self.now))
        self.assertEqual(self.report.pin[1:], (.4,.6))
        for changes in (dict(room=None),dict(channel=4),dict(room=1),dict(picked=True),
                        dict(seller='Other'),dict(status='reported')):
            self.assertTrue(self.report.warning(replace(self.row,**changes), self.now))
        self.assertIn('Conflicting location reports', self.report.warning(replace(self.row,channel=37), self.now))
        self.assertFalse(self.report.warning(self.row, self.now + LISTING_TTL))
        self.assertFalse(self.report.warning(replace(self.row, approximate=True,last_seen=1), self.now))
        self.assertFalse(self.report.warning(replace(self.row, price=17000, quantity=2), self.now))

    def test_older_matching_shop_is_labelled_and_cannot_outlive_its_cutoff(self):
        prior = parse_seller(dict(self.doc,age=1920),self.row.seller,self.now)
        self.assertFalse(prior.warning(self.row,self.now))
        self.assertIsNone(parse_seller(dict(self.doc,age=7200),self.row.seller,self.now).pin)
        self.assertTrue(replace(prior, seen=self.now-7200).warning(self.row,self.now))

    def test_small_room_webp_needs_exact_format_and_room(self):
        image = QImage(260, 180, QImage.Format.Format_RGB32)
        image.fill(QColor('#4574bf'))
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self.assertTrue(image.save(buffer, 'WEBP'))
        encoded = base64.b64encode(buffer.data()).decode()
        room = dict(id=80002007, x=.849, y=.719, webp=encoded)

        def report(**changes):
            return parse_seller(dict(self.doc, map=dict(room, **changes)), 'Seller0', self.now)

        pin = report().pin
        self.assertIsNotNone(pin)
        self.assertEqual(pin[0].size(), image.size())
        self.assertEqual(pin[1:], (.849, .719))
        for bad in (dict(id=80002006), dict(y=2), dict(cached=True),
                    dict(jpeg=encoded), dict(webp=encoded[:-8]), dict(webp='A'*700000),
                    dict(webp=self.doc['map']['jpeg'])):
            self.assertIsNone(report(**bad).pin)
        self.assertIsNone(parse_seller(dict(self.doc, map=dict(self.doc['map'], jpeg=encoded)),
                                       'Seller0', self.now).pin)

    def test_bad_or_missing_pin_is_unavailable(self):
        for change in ({'id':80002008},{'x':float('nan')},{'y':-1},{'x':1.05},
                       {'jpeg':'not a jpeg'},{'jpeg':'A'*700000}):
            report = parse_seller(dict(self.doc, map=dict(self.doc['map'], **change)), 'seller0', self.now)
            self.assertIsNone(report.pin)
            self.assertEqual(report.warning(self.row, self.now), 'No verified marker for this room')


class SellerServiceTests(cases.ListingTestCase):
    def test_preview_is_temporary_and_does_not_replace_good_results(self):
        self.load()
        self.service._preview(cases.page_document(self.now,3))
        self.assertEqual(len(self.service.preview_for(ITEM).rows),3)
        self.assertIsNone(self.cache.get('market-listings',provider_id(ITEM)))
        self.service.request_shop(self.owner, 'Seller1')
        self.assertEqual(self.shop_fetcher.requests,['Seller1'])
        self.assertEqual(self.shop_fetcher.identity, provider_id(ITEM))
        self.assertEqual(self.service.fetching,ITEM)
        self.accept(cases.page_document(self.now,4))
        self.assertIsNone(self.service.preview_for(ITEM))
        self.assertEqual(self.service.shop_fetching,'Seller1')
        self.shop_fetcher.ready.emit(seller_document('Seller1'))
        self.assertEqual(self.service.shop_for('seller1').channel,3)
        self.now+=30
        self.assertTrue(self.service.request_refresh(self.owner))
        self.service._preview(cases.page_document(self.now,2))
        self.assertIsNone(self.service.preview_for(ITEM))
        self.fetcher.failed.emit('test')
        self.until(lambda:not self.service.operation)
        self.assertEqual(len(self.service.state(ITEM).snapshot.rows),4)

    def test_verified_pin_can_arrive_during_list_expansion(self):
        self.load()
        self.service._preview(cases.page_document(self.now,3))
        self.service.request_shop(self.owner,'Seller0')
        self.assertTrue(self.service.loading(ITEM))
        self.shop_fetcher.ready.emit(seller_document())
        self.assertTrue(self.service.loading(ITEM))
        self.assertIsNotNone(self.service.shop_for('Seller0').pin)
        self.accept(cases.page_document(self.now,5))
        self.service.request_shop(self.owner,'Seller0')
        self.assertEqual(self.shop_fetcher.requests,['Seller0'])
        self.assertEqual(len(self.service.state(ITEM).snapshot.rows),5)

    def test_preview_pin_failure_cannot_end_the_item_request(self):
        self.load()
        self.service._preview(cases.page_document(self.now,2))
        self.service.request_shop(self.owner,'Seller0')
        self.shop_fetcher.failed.emit('unavailable')
        self.assertTrue(self.service.loading(ITEM))
        self.accept(cases.page_document(self.now,4))
        self.assertFalse(self.service.state(ITEM).error)
        self.assertTrue(self.service.shop_for('Seller0').unavailable)

    def test_hidden_interest_cancels_queued_seller_and_invalid_preview_rejected(self):
        self.load()
        for doc in (dict(cases.page_document(self.now,1),id='basil:01082001'),
                    cases.page_document(self.now,65),cases.page_document(self.now,0)):
            self.service._preview(doc)
            self.assertIsNone(self.service.preview_for(ITEM))
        self.service._preview(cases.page_document(self.now,3))
        self.busy=True
        self.service.request_shop(self.owner,'Seller0')
        self.assertIsNotNone(self.service.shop_pending)
        self.service.set_interest(self.owner,None)
        self.busy=False
        self.accept(cases.page_document(self.now,4))
        self.assertEqual(len(self.fetcher.requests),1)
        self.assertIsNone(self.service.shop_pending)

    def test_latest_click_only_and_seller_failures_independent_of_prices(self):
        self.load(); self.accept(cases.page_document(self.now,4))
        original = self.service.state(ITEM)
        self.service.request_shop(self.owner,'NotListed')
        self.assertIsNone(self.service.shop_fetching)
        for name in ('Seller0','Seller1','Seller2'):
            self.service.request_shop(self.owner,name)
        self.assertEqual(self.service.shop_fetching,'Seller0')
        self.shop_fetcher.ready.emit(seller_document('Other'))
        self.assertTrue(self.service.shop_for('Seller0').unavailable)
        self.assertEqual(self.service.shop_fetching,'Seller2')
        self.shop_fetcher.failed.emit('ignored')
        self.assertTrue(self.service.shop_for('Seller2').unavailable)
        self.assertIs(self.service.state(ITEM),original)
        self.service.request_shop(self.owner,'Seller2')
        self.assertIsNone(self.service.shop_fetching)
        self.assertEqual(self.shop_fetcher.requests,['Seller0','Seller2'])
        self.assertEqual(len(self.fetcher.requests),1)
        self.now+=LISTING_TTL
        self.assertIsNone(self.service.shop_for('Seller2'))


class ShopUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases.ListingWidgetTests.setUpClass()

    def setUp(self):
        self.case=c=cases.ListingWidgetTests()
        c.setUp()
        self.addCleanup(c.tearDown)
        from PySide6.QtCore import QSettings
        from price_lens import LEGACY_APP_NAME
        prefs = QSettings('LocalTools', LEGACY_APP_NAME)
        old = prefs.value('whereSeenOrder')
        self.addCleanup(prefs.setValue, 'whereSeenOrder', old) if old else self.addCleanup(prefs.remove, 'whereSeenOrder')
        prefs.remove('whereSeenOrder')
        c.host.resize(252,330)
        c.tabs.setCurrentWidget(c.panel)
        c.until(lambda:bool(c.fetcher.requests))
        data=cases.page_document(c.now,6)
        data['listings'][1].update(price=5000,channel=10)
        data['listings'][2].update(channel=None)
        data['listings'][4].update(lastSeen=cases.iso(c.now-72))
        c.accept(data)
        c.app.processEvents()
        self.panel=c.panel
        self.view=c.panel.listing_view

    def test_filters_remember_only_newest_or_cheapest_without_network_calls(self):
        w=self.panel
        self.assertEqual([w.order.itemText(i) for i in range(w.order.count())], ['Newest','Cheapest'])
        self.assertEqual(w.order.currentIndex(), 0)
        w.order.setCurrentIndex(1)
        self.assertEqual(w.preferences.value('whereSeenOrder'), 'Cheapest')
        self.assertEqual(w.rows[0].listing.seller,'Seller1')
        w.channel.setCurrentIndex(w.channel.findData(10))
        self.assertEqual(len(w.rows),1)
        w.channel.setCurrentIndex(w.channel.findData(0))
        self.assertEqual(w.rows[0].listing.seller,'Seller2')
        w.channel.setCurrentIndex(0)
        w.order.setCurrentIndex(0)
        self.assertEqual([r.listing.seller for r in w.rows],[f'Seller{i}' for i in (0,1,4,2,3,5)])
        self.assertEqual(len(self.case.fetcher.requests),1)

    def test_unverified_position_needs_no_lookup(self):
        self.view.toggle(3)
        self.assertEqual(self.view.detail.notice.text(), 'Channel unconfirmed')
        self.assertIsNone(self.view.detail.map.pin)
        self.assertFalse(self.case.shop_fetcher.requests)
        self.assertEqual(len(self.case.fetcher.requests),1)

    def test_partial_table_keeps_a_verified_pin_only_for_unchanged_offer(self):
        c=self.case;w=self.panel
        from dataclasses import replace
        page=w.page
        partial=replace(page,rows=(page.rows[0],))
        w.update_content(partial,c.now)
        self.view.toggle(0)
        c.shop_fetcher.ready.emit(seller_document())
        w.update_content(page,c.now)
        self.assertEqual(self.view.selection,page.rows[0])
        self.assertTrue(self.view.detail.map.isVisible())
        self.assertEqual(c.shop_fetcher.requests,['Seller0'])
        moved=replace(page.rows[0],room=9)
        w.update_content(replace(page,rows=(moved,*page.rows[1:])),c.now)
        self.assertIsNone(self.view.selection)
        self.assertFalse(self.view.detail_clip.isVisible())

    def test_late_reply_after_switch_and_after_collapse_is_inert(self):
        c=self.case;v=self.view
        v.toggle(0)
        v.toggle(1)
        c.shop_fetcher.ready.emit(seller_document())
        self.assertEqual(v.selection.seller,'Seller1')
        self.assertIsNone(v.detail.map.pin)
        self.assertEqual(c.service.shop_fetching,'Seller1')
        v.collapse()
        c.shop_fetcher.ready.emit(seller_document('Seller1'))
        self.assertEqual(v.gap,0)
        self.assertIsNone(v.selection)
        self.assertFalse(v.detail_clip.isVisible())

    def test_older_pin_has_an_explicit_age(self):
        self.view.toggle(0)
        self.case.shop_fetcher.ready.emit(seller_document(age=3600))
        self.assertTrue(self.view.detail.map.isVisible())
        self.assertIn('Last known position',self.view.detail.notice.text())
        self.assertIn('1h',self.view.detail.notice.text())

    def test_refresh_retries_an_unavailable_expanded_position_only_after_cooldown(self):
        c=self.case
        self.view.toggle(0)
        c.shop_fetcher.failed.emit('offline')
        self.assertIn('try Refresh',self.view.detail.notice.text())
        self.assertFalse(c.service.request_refresh(self.panel))
        self.assertIsNotNone(c.service.shop_for('Seller0'))
        data=c.service.state(ITEM).document
        c.now+=31
        self.assertTrue(c.service.request_refresh(self.panel))
        self.assertIsNone(c.service.shop_for('Seller0'))
        c.accept(data)
        c.until(lambda:c.service.shop_fetching=='Seller0')
        c.shop_fetcher.ready.emit(seller_document())
        self.assertIsNotNone(self.view.detail.map.pin)

    def test_old_listing_keeps_its_sale_age_and_uses_verified_position(self):
        c=self.case
        old=cases.page_document(c.now,1)
        old['listings'][0]['lastSeen']=cases.iso(c.now-3600)
        self.panel.update_content(parse_listings(old,ITEM,c.now),c.now)
        self.view.toggle(0)
        self.assertEqual(c.service.shop_fetching,'Seller0')
        c.shop_fetcher.ready.emit(seller_document())
        self.assertIn('Last known position',self.view.detail.notice.text())
        self.assertIsNotNone(self.view.detail.map.pin)
        self.assertAlmostEqual(self.view.selection.last_seen,c.now-3600,delta=1)

    def test_fixed_controls_and_two_line_rows_leave_space_for_the_map(self):
        c=self.case
        c.host.resize(490,480)
        c.app.processEvents()
        box,_,place,_=self.view.boxes[0]
        self.assertEqual(place,0)
        self.assertLess(box.height(),55)
        position=self.panel.channel.mapTo(self.panel,self.panel.channel.rect().topLeft())
        self.view.toggle(0)
        c.shop_fetcher.ready.emit(seller_document())
        c.app.processEvents()
        self.assertGreater(self.view.detail.map.height(),114)
        bar=self.panel.verticalScrollBar()
        bar.setValue(bar.maximum())
        self.assertGreater(bar.value(),0)
        self.assertEqual(self.panel.channel.mapTo(self.panel,self.panel.channel.rect().topLeft()),position)

    def test_real_click_and_conflict_and_return(self):
        c=self.case;v=self.view;start=v.height()
        QTest.mouseClick(v,Qt.MouseButton.LeftButton,pos=v.boxes[0][0].center())
        self.assertEqual(c.service.shop_fetching,'Seller0')
        c.shop_fetcher.ready.emit(seller_document())
        c.app.processEvents()
        self.assertIsNotNone(v.detail.map.pin)
        self.assertTrue(v.detail.map.isVisible())
        self.assertTrue(v.detail.notice.isHidden())
        self.assertGreater(v.height(),start)
        self.assertEqual(v.hit(v.boxes[1][0].center()),None)
        v.toggle(0)
        self.assertIsNone(v.selection)
        self.assertEqual(v.height(),start)
        v.toggle(1)
        c.shop_fetcher.ready.emit(seller_document('Seller1'))
        self.assertIn('Conflicting location reports',v.detail.notice.text())
        self.assertIsNone(v.detail.map.pin)
        self.panel.order.setCurrentIndex(1)
        self.assertIsNone(v.selection)
        self.assertEqual(c.shop_fetcher.requests,['Seller0','Seller1'])
        self.assertEqual(len(c.fetcher.requests),1)

    def test_animated_reveal_closes_and_refreshes_without_lending_pin(self):
        c=self.case;v=self.view
        c.app.setProperty('reduceMotion',False)
        v.toggle(0)
        c.shop_fetcher.ready.emit(seller_document())
        QTest.qWait(90)
        self.assertGreater(v.gap,0)
        self.assertLess(v.gap,v.target_gap)
        QTest.qWait(155)
        self.assertEqual(v.gap,v.target_gap)
        v.collapse()
        QTest.qWait(230)
        self.assertEqual(v.gap,0)
        v.toggle(0)
        c.now+=30
        self.assertTrue(c.service.request_refresh(c.panel))
        c.accept(cases.page_document(c.now,3))
        self.assertIsNone(v.selection)
        self.assertFalse(v.detail_clip.isVisible())


class ShopTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_partial_line_and_final_document_in_one_read(self):
        class FakePipe:
            def __init__(self):
                self.parts = [b'{"pre',b'view":{"listings":[]}}\n{"done":true}\n']
            def readAllStandardOutput(self):
                return self.parts.pop(0)
        with tempfile.TemporaryDirectory() as folder:
            fetcher = ListingFetcher(Path(folder))
            proc = fetcher.process
            lead = []
            fetcher.preview.connect(lead.append)
            try:
                fetcher.active = True
                fetcher.process = FakePipe()
                fetcher.read_output()
                self.assertFalse(lead)
                fetcher.read_output()
                self.assertEqual(lead,[dict(listings=[])])
                self.assertEqual(json.loads(fetcher.output),dict(done=True))
            finally:
                fetcher.process = proc
                fetcher.close()
                fetcher.deleteLater()

    def test_retained_position_helper_handles_followups_without_restarting(self):
        helper=market_binary(Path.cwd())
        if not helper.exists() or (sys.platform=='linux' and not os.environ.get('DISPLAY')):
            self.skipTest('requires the native helper in an isolated session')
        with tempfile.TemporaryDirectory() as tmp:
            fetcher=ListingFetcher(Path(tmp)/'private')
            command=fetcher.command
            fetcher.command=lambda:command()+['--self-test']
            fetcher.keep_item=True
            fetcher.identity='basil:04000014'
            results=[]
            fetcher.ready.connect(results.append)
            def request(seller):
                fetcher.seller=seller
                results.clear()
                fetcher.start()
                deadline=time.monotonic()+8
                while not results and time.monotonic()<deadline:
                    QTest.qWait(20)
                self.assertTrue(results,fetcher.last_failure)
                return results[0]
            try:
                self.assertEqual(request('Seller1')['channel'],8)
                pid=fetcher.process.processId()
                self.assertGreater(pid,0)
                self.assertTrue(fetcher.reusable('basil:04000014'))
                self.assertFalse(fetcher.reusable('cash:04000014'))
                self.assertEqual(request('Seller2'),{'kind':'unavailable'})
                fetcher.cached_rooms=(3,)
                self.assertEqual(request('Seller1')['map']['cached'],True)
                self.assertEqual(fetcher.process.processId(),pid)
                self.assertIn('reuse',fetcher.milestones)
                fetcher.idle.timeout.emit()
                self.assertFalse(fetcher.reusable(fetcher.identity))
            finally:
                fetcher.close()

    def test_public_seller_fixture_and_first_batch(self):
        helper=market_binary(Path.cwd())
        if not helper.exists() or (sys.platform=='linux' and not os.environ.get('DISPLAY')):
            self.skipTest('requires the native helper in an isolated session')
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args):
                return subprocess.run([str(helper),'--profile',tmp,'--self-test',*args],capture_output=True,timeout=25)
            out=run('--shop-seller','Seller1')
            self.assertEqual(out.returncode,0)
            report=parse_seller(json.loads(out.stdout),'Seller1',time.time())
            self.assertEqual((report.channel,report.room),(8,3))
            self.assertAlmostEqual(report.checked-report.seen,120)
            for ident,owner in [('basil:04000014','Seller2'),('cash:04000014','Seller1')]:
                rejected=run('--listing-item',ident,'--shop-seller',owner)
                self.assertEqual(rejected.returncode,0)
                self.assertEqual(json.loads(rejected.stdout),{'kind':'unavailable'})
            self.assertEqual(run('--listing-item','bad','--shop-seller','Seller1').returncode,2)
            self.assertEqual(run('--listing-item','basil:04000014','--preview-rows','--shop-seller','Seller1').returncode,2)
            self.assertNotIn('goods',json.loads(out.stdout))
            self.assertEqual(run('--shop-seller','not&safe').returncode,2)
            self.assertEqual(run('--cached-rooms','bad','--shop-seller','Seller1').returncode,2)
            hit=run('--cached-rooms','001'+'0'*17,'--shop-seller','Seller1')
            self.assertEqual(json.loads(hit.stdout)['map'],dict(id=80002003,x=.21,y=.47,cached=True))
            replies=run('--preview-rows','--listing-item',provider_id(ITEM))
            lead,middle,final=map(json.loads,replies.stdout.splitlines())
            self.assertEqual(len(lead['preview']['listings']),1)
            self.assertEqual(middle['preview']['listings'],final['listings'][:2])
            self.assertEqual(middle['preview']['expectedCount'],3)
            self.assertEqual(len(final['listings']),3)
            self.assertTrue(lead['preview']['listings'][0]['approximate'])
            self.assertEqual(lead['preview']['listings'][0], final['listings'][0])
