"""Sighting identity, bounded asynchronous caching and visible-only card demand."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PySide6.QtCore import QObject, QEvent, QCoreApplication, Qt, Signal
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from PySide6.QtTest import QTest

from price_lens.data import Cache
from price_lens.domain import Catalog, Item
from price_lens.listing_service import REFRESH_COOLDOWN, ListingFetcher, ListingService
from price_lens.listing_widgets import WhereSeenPanel
from price_lens.market_listings import LISTING_TTL, parse_listings, provider_id, valid_provider_id
from price_lens.motion import AnimatedTabs
from price_lens.platform_paths import market_binary
from price_lens.sale_history import parse_sale_history
from price_lens.sale_history_widgets import PriceHistoryPanel
from price_lens.search import PriceSearch


ITEM = Item(1082000, 'Work Gloves', equipment=True)


def iso(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat()


def document(item=ITEM, now=None, **row):
    now = time.time() if now is None else now
    identity = provider_id(item)
    return {'version':2, 'kind':'item', 'market':'Classic World', 'id':identity,
            'generated_at':iso(now),
            'catalog':{'id':identity, 'catalogId':identity, 'name':item.name,
                       'unitBasis':'set' if item.per_set else 'item'},
            'listings':[dict(seller='Seller', location='Free Market <7>', channel=3,
                             channelRoom=7, price=15000, qty=1, stock=None,
                             lastSeen=iso(now-60), up=True, **row)]}


def sale_day(now, ago=0, *, price=3000, count=12, prices=()):
    day = datetime.fromtimestamp(now, timezone.utc).date() - timedelta(days=ago)
    return {'date': day.isoformat(), 'median': price, 'sold': count, 'prices': list(prices)}


class ListingParserTests(unittest.TestCase):
    def test_sightings_preserve_asking_stack_location_and_distinct_ages(self):
        value = document(now=100000)
        value['listings'][0].update(qty=3, price=90000, stock=6)
        parsed = parse_listings(value, ITEM, 100100)
        self.assertEqual((parsed.checked_at, parsed.published_at), (100100,100000))
        row = parsed.rows[0]
        self.assertEqual((row.price,row.quantity,row.stock,row.place,row.last_seen),
                         (90000,3,6,'CH 3 · FM 7',99940))
        value['listings'][0].update(location='Perion Street Corner', channelRoom=None, channel=33)
        self.assertEqual(parse_listings(value,ITEM,100100).rows[0].place,'CH 33 · Perion Street Corner')

    def test_world_name_id_alias_unit_and_publication_must_all_match(self):
        changes = [dict(market='Other'),dict(kind='list'),dict(version=1),dict(id='basil:01082001'),
                   dict(generated_at='wrong'),dict(generated_at=iso(time.time()+301))]
        for change in changes:
            value = document();value.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):parse_listings(value,ITEM)
        for key,value in [('catalogId','cash:01082000'),('id','basil:01082001'),
                          ('name','Brown Work Gloves'),('unitBasis','set')]:
            data=document();data['catalog'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):parse_listings(data,ITEM)

    def test_invalid_sold_out_and_incomplete_rows_are_not_offers(self):
        for change in [dict(up=False),dict(stock=0),dict(price=-1),dict(price=1.5),
                       dict(qty=True),dict(lastSeen='wrong'),dict(seller=''),dict(seller='x\ny')]:
            value=document();value['listings'][0].update(change)
            with self.subTest(change=change):self.assertEqual(parse_listings(value,ITEM).rows,())

    def test_empty_misses_and_nx_set_units_are_valid_without_any_price_quote(self):
        item=replace(ITEM,cash=True,per_set=True)
        value=document(item);value['listings']=[]
        parsed=parse_listings(value,item)
        self.assertEqual(parsed.identity,'cash:01082000');self.assertEqual(parsed.rows,())
        self.assertFalse(hasattr(parsed,'quote'))

    def test_rows_are_deduplicated_newest_first_and_capped(self):
        value=document(now=100000)
        base=value['listings'][0]
        value['listings']=[dict(base,seller=f'Seller{i}',lastSeen=iso(99900+i)) for i in range(110)]
        value['listings']+=value['listings'][:5]
        parsed=parse_listings(value,ITEM,100100)
        self.assertEqual(len(parsed.rows),100);self.assertTrue(parsed.more)
        self.assertEqual(parsed.rows[0].seller,'Seller109')

    def test_identity_cannot_inject_a_helper_script_or_request_path(self):
        for identity in ['basil:01082000\n','basil:01082000/../x',"cash:00000001';alert(1)//",'basil:1',None]:
            self.assertFalse(valid_provider_id(identity))
        self.assertTrue(valid_provider_id('cash:05011111'))
        with self.assertRaises(ValueError):provider_id(replace(ITEM,game_id=True))

    def test_history_keeps_reported_units_and_checks_sparse_prices_against_aggregates(self):
        now = time.time()
        rows = [sale_day(now, price=4000.5, count=2, prices=(5001, 3000)),
                sale_day(now, 8, price=400, count=2, prices=(200, 300))]
        result = parse_sale_history(rows, now, now)
        self.assertEqual([day.median for day in result.days], [400, 4000.5])
        self.assertEqual(result.days[0].prices, ())
        self.assertEqual(result.days[1].prices, (3000, 5001))
        self.assertEqual(result.days[1].count, 2)

    def test_out_of_window_duplicate_or_invalid_daily_reports_are_unavailable(self):
        now = time.time()
        day = sale_day(now)
        for rows in ([day, day], [sale_day(now, -1)], [sale_day(now, 30)],
                     [dict(day, median=float('nan'))], [dict(day, sold=True)],
                     [dict(day, date='2026-02-30')], {'wrong_shape': True}):
            with self.subTest(rows=rows):
                self.assertIsNone(parse_sale_history(rows, now, now))
        self.assertEqual(parse_sale_history([], now, now).days, ())


class FakeFetcher(QObject):
    ready=Signal(object)
    failed=Signal(str)
    def __init__(self):super().__init__();self.identity='';self.requests=[];self.closed=False
    def start(self):self.requests.append(self.identity)
    def close(self):self.closed=True


class ListingTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.cache=Cache(Path(self.directory.name)/'cache.sqlite')
        self.fetcher=FakeFetcher();self.now=time.time();self.busy=False
        self.service=ListingService(self.cache,fetcher=self.fetcher,clock=lambda:self.now,market_busy=lambda:self.busy)
        self.owner=QObject()

    def tearDown(self):
        self.service.close();self.service.wait_closed();self.service.deleteLater()
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents();self.directory.cleanup()

    def until(self,predicate,timeout=3):
        end=time.monotonic()+timeout
        while not predicate() and time.monotonic()<end:self.app.processEvents();time.sleep(.001)
        self.assertTrue(predicate())

    def load(self,item=ITEM):
        self.service.set_interest(self.owner,item)
        self.until(lambda:bool(self.fetcher.requests))

    def accept(self,data=None,item=ITEM):
        self.fetcher.ready.emit(document(item,self.now) if data is None else data)
        self.until(lambda:not self.service.operation and not self.service.fetching)


class ListingServiceTests(ListingTestCase):

    def test_demand_and_repeat_interest_never_poll_api_and_expiry_refreshes_once(self):
        self.assertFalse(self.fetcher.requests)
        self.load();self.accept()
        for _ in range(100):self.service.set_interest(self.owner,ITEM)
        self.assertEqual(self.fetcher.requests,['basil:01082000'])
        self.now+=LISTING_TTL-1;self.service._pump();self.assertEqual(len(self.fetcher.requests),1)
        self.now+=2;self.service._pump();self.assertEqual(len(self.fetcher.requests),2)
        self.service._pump();self.assertEqual(len(self.fetcher.requests),2)

    def test_empty_sightings_are_cached_and_survive_service_restart(self):
        self.load();empty=document(ITEM,self.now);empty['listings']=[];self.accept(empty)
        self.assertEqual(self.service.state(ITEM).snapshot.rows,())
        self.service.close();self.service.wait_closed()
        self.fetcher=FakeFetcher()
        self.service=ListingService(self.cache,fetcher=self.fetcher,clock=lambda:self.now)
        self.service.set_interest(self.owner,ITEM)
        self.until(lambda:self.service.state(ITEM) is not None)
        self.assertFalse(self.fetcher.requests);self.assertEqual(self.service.state(ITEM).snapshot.rows,())
        self.now += REFRESH_COOLDOWN
        self.assertTrue(self.service.request_refresh(self.owner))
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)])

    def test_failure_retains_last_good_and_has_no_immediate_retry(self):
        self.load();self.accept();previous=self.service.state(ITEM).snapshot
        self.now+=LISTING_TTL+1;self.service._pump();self.fetcher.failed.emit('Private unbounded error')
        self.until(lambda:not self.service.operation)
        self.assertEqual(self.service.state(ITEM).snapshot,previous)
        self.assertNotIn('Private',self.service.state(ITEM).error)
        for _ in range(20):self.service.set_interest(self.owner,ITEM)
        self.assertEqual(len(self.fetcher.requests),2)

    def test_manual_refresh_bypasses_fresh_cache_and_preserves_sighting_times(self):
        self.load()
        data = document(ITEM, self.now)
        self.accept(data)
        original = self.service.state(ITEM).snapshot
        self.assertFalse(self.service.request_refresh(self.owner))

        self.now += REFRESH_COOLDOWN
        self.assertTrue(self.service.request_refresh(self.owner))
        self.assertTrue(self.service.loading(ITEM))
        self.assertFalse(self.service.request_refresh(self.owner))
        self.assertIs(self.service.state(ITEM).snapshot, original)
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)] * 2)

        self.accept(data)
        updated = self.service.state(ITEM).snapshot
        self.assertEqual(updated.checked_at, self.now)
        self.assertEqual(updated.published_at, original.published_at)
        self.assertEqual(updated.rows, original.rows)
        self.now += LISTING_TTL - 1
        self.service._pump()
        self.assertEqual(len(self.fetcher.requests), 2)

    def test_manual_failure_keeps_saved_rows_and_retries_after_the_cooldown(self):
        self.load()
        self.accept()
        previous = self.service.state(ITEM).snapshot
        self.now += REFRESH_COOLDOWN
        self.assertTrue(self.service.request_refresh(self.owner))
        self.fetcher.failed.emit('Failed refresh')
        self.until(lambda: not self.service.loading(ITEM))

        state = self.service.state(ITEM)
        self.assertIs(state.snapshot, previous)
        self.assertTrue(state.error)
        self.assertEqual(self.service.refresh_delay(ITEM), REFRESH_COOLDOWN)
        self.assertFalse(self.service.request_refresh(self.owner))
        self.now += REFRESH_COOLDOWN
        self.assertTrue(self.service.request_refresh(self.owner))
        self.assertEqual(len(self.fetcher.requests), 3)

    def test_queued_manual_refresh_waits_for_market_and_drops_hidden_demand(self):
        self.load()
        self.accept()
        self.now += REFRESH_COOLDOWN
        self.busy = True
        self.assertTrue(self.service.request_refresh(self.owner))
        self.assertTrue(self.service.loading(ITEM))
        self.assertFalse(self.service.request_refresh(self.owner))
        self.assertEqual(len(self.fetcher.requests), 1)

        self.service.set_interest(self.owner, None)
        self.assertFalse(self.service.loading(ITEM))
        self.assertFalse(self.service.request_refresh(self.owner))
        self.busy = False
        self.service._pump()
        self.assertEqual(len(self.fetcher.requests), 1)

        self.service.set_interest(self.owner, ITEM)
        self.busy = True
        self.assertTrue(self.service.request_refresh(self.owner))
        self.busy = False
        self.service._pump()
        self.service._pump()
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)] * 2)

    def test_memory_cache_does_not_lend_sightings_to_another_name_or_unit(self):
        self.load();self.accept()
        self.assertIsNotNone(self.service.state(ITEM).snapshot)
        self.assertIsNone(self.service.state(replace(ITEM,name='Brown Work Gloves')))
        self.assertIsNone(self.service.state(replace(ITEM,per_set=True)))
        self.assertNotIn('sales',self.cache.get('market-listings',provider_id(ITEM))['document'])

    def test_wrong_item_reply_is_rejected_and_last_good_survives(self):
        self.load();self.accept();previous=self.service.state(ITEM).snapshot
        self.now+=LISTING_TTL+1;self.service._pump()
        bad=document(ITEM,self.now);bad['catalog']['catalogId']='basil:01082001'
        self.fetcher.ready.emit(bad);self.until(lambda:not self.service.operation)
        self.assertEqual(self.service.state(ITEM).snapshot,previous)
        self.assertTrue(self.service.state(ITEM).error)

    def test_hiding_during_full_market_refresh_removes_pending_demand(self):
        self.busy=True;self.service.set_interest(self.owner,ITEM)
        self.until(lambda:self.service.state(ITEM) is not None)
        self.assertFalse(self.fetcher.requests)
        self.service.set_interest(self.owner,None);self.busy=False;self.service._pump()
        self.assertFalse(self.fetcher.requests);self.assertFalse(self.service.timer.isActive())

    def test_newest_selection_replaces_pending_network_demand(self):
        self.load();other=replace(ITEM,game_id=1082001,name='Other Gloves')
        third=replace(ITEM,game_id=1082002,name='Third Gloves')
        self.service.set_interest(self.owner,other);self.service.set_interest(self.owner,third)
        self.fetcher.ready.emit(document(ITEM,self.now))
        self.until(lambda:len(self.fetcher.requests)==2)
        self.assertEqual(self.fetcher.requests,['basil:01082000','basil:01082002'])

    def test_closed_service_ignores_late_result(self):
        self.load();self.service.close();self.fetcher.ready.emit(document(ITEM,self.now))
        self.app.processEvents();self.assertIsNone(self.service.state(ITEM).snapshot)

    def test_history_and_sightings_share_one_cache_and_preserve_independent_ages(self):
        self.load()
        first = document(ITEM, self.now)
        first['history'] = [sale_day(self.now, price=3500, count=2, prices=(3200, 3800))]
        first['sales'] = [{'private': 'never persisted'}]
        self.accept(first)
        history = self.service.state(ITEM).history
        self.assertEqual(history.days[0].prices, (3200, 3800))
        self.assertNotIn('never persisted', json.dumps(self.cache.get('market-listings', provider_id(ITEM))))

        self.now += REFRESH_COOLDOWN
        self.assertTrue(self.service.request_refresh(self.owner))
        newer = document(ITEM, self.now)
        newer['listings'][0]['price'] = 30000
        newer['history'] = [{'unexpected': True}]
        self.accept(newer)
        state = self.service.state(ITEM)
        self.assertIs(state.history, history)
        self.assertEqual(state.snapshot.rows[0].price, 30000)
        self.assertGreater(state.snapshot.checked_at, history.checked_at)

        self.service.close();self.service.wait_closed()
        self.fetcher = FakeFetcher()
        self.service = ListingService(self.cache, fetcher=self.fetcher, clock=lambda: self.now)
        self.service.set_interest(self.owner, ITEM)
        self.until(lambda: self.service.state(ITEM) is not None)
        self.assertEqual(self.service.state(ITEM).history, history)
        self.assertEqual(self.fetcher.requests, [])

    def test_legacy_sightings_stay_visible_during_one_shared_history_fill(self):
        self.cache.put('market-listings', provider_id(ITEM),
                       {'checked_at': self.now, 'attempt_at': self.now, 'document': document(ITEM, self.now)})
        self.load()
        self.assertEqual(self.service.state(ITEM).snapshot.rows[0].price, 15000)
        self.assertIsNone(self.service.state(ITEM).history)
        self.accept(dict(document(ITEM, self.now), history=[]))
        self.assertEqual(self.service.state(ITEM).history.days, ())
        self.service._pump()
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)])


class ListingWidgetTests(ListingTestCase):
    def test_cached_sightings_do_not_build_hidden_rows_while_other_cards_animate(self):
        from price_lens.listing_widgets import ListingRow
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests));self.accept()
        self.tabs.setCurrentIndex(0);self.app.processEvents()
        with patch('price_lens.listing_widgets.ListingRow',wraps=ListingRow) as rows:
            candidate=WhereSeenPanel(ITEM,self.service,selected=lambda:self.tabs.currentWidget() is candidate)
            self.tabs.addTab(candidate,'Other item')
            for _ in range(5):self.service.changed.emit(ITEM.game_id);candidate.refresh()
            rows.assert_not_called();self.assertIsNone(candidate.widget())
            self.assertFalse(candidate.timer.isActive())
            self.tabs.setCurrentWidget(candidate);self.app.processEvents()
            self.assertEqual(len(candidate.rows),1);rows.assert_called_once()

    def setUp(self):
        super().setUp()
        self.app.setProperty('reduceMotion',True)
        self.host=QWidget();self.host.resize(250,300);layout=QVBoxLayout(self.host)
        self.tabs=AnimatedTabs();layout.addWidget(self.tabs)
        self.tabs.addTab(QWidget(),'Overview')
        self.panel=WhereSeenPanel(ITEM,self.service,selected=lambda:self.tabs.currentWidget() is self.panel)
        self.history=PriceHistoryPanel(ITEM,self.service,selected=lambda:self.tabs.currentWidget() is self.history)
        self.tabs.addTab(self.panel,'Where seen')
        self.tabs.addTab(self.history,'History')
        self.tabs.currentChanged.connect(self.panel.sync)
        self.tabs.currentChanged.connect(self.history.sync)
        self.host.show();self.app.processEvents()

    def tearDown(self):
        self.host.close();self.host.deleteLater();self.app.processEvents();super().tearDown()

    def test_inactive_subtab_never_fetches_and_rows_remain_stable_on_age_ticks(self):
        self.assertFalse(self.fetcher.requests)
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests));self.accept()
        self.assertEqual(len(self.panel.rows),1);row=self.panel.rows[0]
        for _ in range(5):self.panel.refresh()
        self.assertIs(self.panel.rows[0],row)
        self.assertIn('CH 3 · FM 7',row.listing.place)
        self.assertGreater(self.panel.listing_view.width(),100)
        self.tabs.setCurrentIndex(0);self.app.processEvents()
        self.assertFalse(self.panel.timer.isActive());self.assertFalse(self.service.interests)

    def test_history_range_and_shared_refresh_only_load_the_selected_detail(self):
        self.assertIsNone(self.history.widget())
        self.tabs.setCurrentWidget(self.panel)
        self.until(lambda: bool(self.fetcher.requests))
        data = dict(document(ITEM, self.now), history=[sale_day(self.now), sale_day(self.now, 9, count=1)])
        self.accept(data)
        self.assertIsNone(self.history.widget())
        self.tabs.setCurrentWidget(self.history)
        self.until(lambda: self.history.built)
        self.assertEqual(self.history.period, 7)
        self.assertEqual(len(self.history.chart.days), 1)
        self.assertIn('12 sales', self.history.detail.text())
        QTest.mouseClick(self.history.periods.button(30), Qt.MouseButton.LeftButton)
        self.assertEqual(len(self.history.chart.days), 2)
        QTest.keyClick(self.history.chart, Qt.Key.Key_Home)
        self.assertIn('1 sale', self.history.detail.text())
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)])
        self.assertEqual(self.history.verticalScrollBar().maximum(), 0)

        self.now += REFRESH_COOLDOWN
        self.history.refresh_timer.timeout.emit()
        series = self.history.chart.series
        QTest.mouseClick(self.history.refresh_button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.fetcher.requests, [provider_id(ITEM)] * 2)
        self.assertIs(self.history.chart.series, series)
        self.fetcher.failed.emit('Network error')
        self.until(lambda: not self.service.loading(ITEM))
        self.assertIs(self.history.chart.series, series)
        self.assertIn('couldn’t refresh', self.history.status.text())
        self.tabs.setCurrentIndex(0)
        self.app.processEvents()
        self.assertFalse(self.history.timer.isActive())
        self.assertFalse(self.service.interests)

    def test_history_with_only_older_data_starts_in_the_30_day_view(self):
        self.tabs.setCurrentWidget(self.history)
        self.until(lambda: bool(self.fetcher.requests))
        self.accept(dict(document(ITEM, self.now), history=[sale_day(self.now, 8, count=1)]))
        self.assertTrue(self.history.periods.button(30).isChecked())
        self.assertEqual(len(self.history.chart.days), 1)

    def test_loaded_results_reveal_once_and_unchanged_refresh_does_not_restart_motion(self):
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests))
        self.app.setProperty('reduceMotion',False);self.accept()
        view=self.panel.listing_view
        self.assertTrue(view.revealing);self.assertEqual(view.animation.duration(),220)
        view.animation.pause();view.animation.setCurrentTime(110)
        held=view.alpha;row=view.rows[0];height=view.height()
        for _ in range(5):self.panel.refresh()
        self.assertEqual(view.alpha,held);self.assertEqual(view.animation.currentTime(),110)
        self.assertIs(view.rows[0],row);self.assertEqual(view.height(),height)
        self.assertEqual(len(self.fetcher.requests),1)
        self.tabs.setCurrentIndex(0);self.tabs.finish_slide();self.app.processEvents()
        self.assertEqual(view.animation.state(),view.animation.State.Stopped)

    def test_refresh_click_keeps_the_rows_and_scroll_position(self):
        self.tabs.setCurrentWidget(self.panel)
        self.until(lambda: bool(self.fetcher.requests))
        data = document(ITEM, self.now)
        base = data['listings'][0]
        data['listings'] = [dict(base, seller=f'Seller {index}') for index in range(15)]
        self.accept(data)
        rows = tuple(self.panel.rows)
        button = self.panel.refresh_button
        bar = self.panel.verticalScrollBar()
        self.until(lambda: bar.maximum() > 100)
        self.assertFalse(button.isEnabled())
        self.assertTrue(self.panel.refresh_timer.isActive())

        self.now += REFRESH_COOLDOWN
        self.panel.refresh_timer.timeout.emit()
        self.assertTrue(button.isEnabled())
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.app.processEvents()
        self.assertEqual(bar.value(), 0)
        self.assertFalse(button.isEnabled())
        self.assertIn('refreshing', self.panel.status.text())
        self.assertEqual(len(self.fetcher.requests), 2)

        self.app.setProperty('reduceMotion', False)
        bar.setValue(100)
        self.accept(data)
        self.assertEqual(bar.value(), 100)
        for before, after in zip(rows, self.panel.rows, strict=True):
            self.assertIs(after, before)
        animation = self.panel.listing_view.animation
        self.assertEqual(animation.state(), animation.State.Stopped)
        self.assertFalse(button.isEnabled())
        self.assertTrue(self.panel.refresh_timer.isActive())

    def test_minimized_window_releases_demand_and_preserves_rows(self):
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests));self.accept()
        self.host.showMinimized();self.app.processEvents();self.panel.sync()
        self.assertFalse(self.panel.timer.isActive());self.assertFalse(self.service.interests)
        self.host.showNormal();self.app.processEvents();self.panel.sync()
        self.assertTrue(self.service.interests);self.assertEqual(len(self.fetcher.requests),1)

    def test_expired_lookup_keeps_old_rows_then_reveals_only_new_sightings(self):
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests))
        self.app.setProperty('reduceMotion',False);self.accept()
        view=self.panel.listing_view;view.animation.setCurrentTime(220)
        original=view.rows[0];self.now+=LISTING_TTL+1;self.service._pump()
        self.until(lambda:len(self.fetcher.requests)==2)
        self.assertIs(view.rows[0],original)
        data=document(ITEM,self.now)
        data['listings']=[dict(data['listings'][0],seller='New seller'),
                          dict(data['listings'][0],lastSeen=iso(original.listing.last_seen))]
        self.accept(data);view.animation.pause();view.animation.setCurrentTime(0)
        self.assertEqual(view.animation.duration(),220)
        self.assertEqual(view.rows[0].listing.seller,'New seller')
        self.assertEqual(view.row_visual(0),(8,0));self.assertEqual(view.row_visual(1)[1],1)
        self.assertIs(view.rows[1],original)
        self.panel.refresh();self.assertEqual(view.animation.currentTime(),0)
        self.assertEqual(len(self.fetcher.requests),2)

    def test_live_slide_reaches_sightings_while_selection_checks_run(self):
        import gc
        self.app.setProperty('reduceMotion',False)
        self.tabs.setCurrentWidget(self.panel);self.until(lambda:bool(self.fetcher.requests));self.accept()
        for _ in range(15):
            self.panel.sync();gc.collect();QTest.qWait(25)
        self.assertFalse(self.tabs.sliding)
        self.assertFalse(self.tabs.widget(0).isVisible())
        self.assertEqual(self.panel.geometry(),self.tabs.stack.contentsRect())
        self.assertTrue(self.tabs.stack.layout().isEnabled())
        self.assertEqual(self.panel.rows[0].listing.seller,'Seller')

    def test_exact_search_without_database_has_tabs_and_no_hidden_listing_request(self):
        prices=PriceSearch()
        try:
            prices.market=SimpleNamespace(listings=self.service)
            prices.set_catalog(Catalog({'items':[{'id':ITEM.game_id,'name':ITEM.name,'category':'Equipment'},
                                                {'id':1082001,'name':'Brown Work Gloves','category':'Equipment'}]}))
            prices.resize(460,680);prices.show()
            prices.query.setText('Work');prices.timer.stop();prices.find_items();prices.results.setCurrentRow(0)
            self.app.processEvents();card=prices.price_view
            self.assertEqual([card.tabs.tabText(i) for i in range(card.tabs.count())],['Overview','Sources','Where seen','History'])
            self.assertLessEqual(card.tabs.tabBar().sizeHint().width(),card.tabs.width())
            self.assertFalse(self.fetcher.requests)
            card.tabs.setCurrentWidget(card.price_history);self.until(lambda:bool(self.fetcher.requests))
            self.accept(dict(document(ITEM, self.now), history=[sale_day(self.now)]))
            self.assertEqual(card.price_history.verticalScrollBar().maximum(), 0)
            prices.results.setCurrentRow(1);self.app.processEvents()
            self.assertIsNot(prices.price_view,card)
            self.assertEqual(prices.price_view.where_seen.item,prices.selected)
            self.assertEqual(prices.price_view.price_history.item,prices.selected)
        finally:
            prices.close();prices.deleteLater();self.app.processEvents()


class NativeListingTests(unittest.TestCase):
    def test_native_local_fixture_projects_history_without_raw_sales_or_private_fields(self):
        binary=market_binary(Path(__file__).resolve().parents[1])
        if not binary.is_file() or not os.environ.get('DISPLAY'):
            self.skipTest('Native helper check runs in isolated Xvfb')
        if sys.platform=='win32':
            check=subprocess.run([str(binary),'--runtime-check'],capture_output=True,timeout=15)
            if check.returncode==10:self.skipTest('Production WebView2 is unavailable in this Windows test environment')
            self.assertEqual(check.returncode,0,check.stderr.decode(errors='replace'))
        with tempfile.TemporaryDirectory() as profile:
            result=subprocess.run([str(binary),'--profile',profile,'--self-test','--listing-item',provider_id(ITEM)],
                                  capture_output=True,timeout=25)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        value=json.loads(result.stdout)
        snapshot = parse_listings(value,ITEM)
        self.assertEqual(snapshot.rows[0].place,'CH 3 · FM 7')
        history = parse_sale_history(value['history'], snapshot.published_at, snapshot.checked_at)
        self.assertEqual(history.days[0].prices, (3000, 5001))
        self.assertEqual(history.days[0].median, 4000.5)
        self.assertNotIn('sales',value);self.assertNotIn(b'private',result.stdout)

    def test_fetcher_keeps_its_item_mode_explicit_and_validates_arguments(self):
        app=QApplication.instance() or QApplication([])
        fetcher=ListingFetcher(Path(tempfile.gettempdir())/'unused-listing-profile')
        try:
            fetcher.identity='basil:01082000'
            self.assertEqual(fetcher.command()[-2:],['--listing-item','basil:01082000'])
            fetcher.identity='basil:01082000/../x'
            with self.assertRaises(ValueError):fetcher.command()
        finally:fetcher.close();fetcher.deleteLater();app.processEvents()
