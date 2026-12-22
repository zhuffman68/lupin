"""Navigate full-size Prices views without losing the selected item or position."""
from unittest.mock import patch
from pathlib import Path
import time
import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage
from price_lens.domain import Catalog,Quote
from price_lens.data import Cache
from price_lens.market_movers import PERIODS
from price_lens.movers_ui import MOVE_ROLE
from price_lens.motion import MotionLabel
from price_lens.snapshot import SnapshotStore
from test_market_movers import archive_feed, publication
import test_ui_context as fixture


class PriceViewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixture.ContextUiTests.setUpClass.__func__(cls)

    def setUp(self):
        fixture.ContextUiTests.setUp(self)
        self.app.setProperty('reduceMotion',True)
        w=self.window;w.timer.stop();w.resize(520,840);w.show()
        for service in (w.reference.extra,w.reference.sources,w.reference.geometry):
            replacement=patch.object(service,'select');replacement.start();self.addCleanup(replacement.stop)
        w.on_reading(fixture.ContextUiTests.reading(self,True))
        row=w.rows[0]
        w.rows=[{**row,'area':{**row['area'],'y':220+40*i},
                 'price':dict(quantity=1,mesos=100+i),'shop_slot':(40,20+40*i,180,40)} for i in range(6)]
        w.render();self.app.processEvents()

    def tearDown(self):
        fixture.ContextUiTests.tearDown(self);self.app.setProperty('reduceMotion',False)

    def select(self):
        self.window.search_panel.select_observed(self.window.catalog.by_id[1],self.window.rows[0])
        self.app.processEvents();return self.window.search_panel.price_view

    def click_switch(self):
        QTest.mouseClick(self.window.onscreen_button,Qt.MouseButton.LeftButton);self.app.processEvents()

    def wait_movers(self):
        panel = self.window.top_movers
        deadline = time.monotonic() + 4
        while panel.loading and time.monotonic() < deadline:
            QTest.qWait(5)
        self.assertFalse(panel.loading)

    def reopen(self):
        p=self.window.search_panel;p.select_observed(p.selected,p.selected_row or {'name':p.selected.name})
        self.app.processEvents()

    def test_identical_unit_offers_share_one_card_and_keep_all_shop_labels(self):
        w=self.window
        for index,row in enumerate(w.rows):
            row['price']=dict(quantity=index+1,mesos=100*(index+1))
        w.render();self.app.processEvents()
        self.assertEqual(len(w.rows),6)
        self.assertEqual(len(w.overlay.rows),6)
        self.assertEqual(len(w.card_views),1)
        self.assertEqual(w.item_gui_context(w.catalog.by_id[1])['_offer_context'],'current')
        card=next(iter(w.card_views.values()))
        w.rows=w.rows[1:]
        w.render();self.app.processEvents()
        self.assertIs(card,next(iter(w.card_views.values())))
        self.assertEqual(card.content_row['shop_slot'],w.rows[0]['shop_slot'])
        QTest.mouseClick(card.fields['name'],Qt.MouseButton.LeftButton)
        self.assertEqual(w.search_panel.selected_row['_offer_context'],'current')
        self.assertEqual(w.onscreen_button.text(),'← On-screen items · 1')

    def test_history_star_and_card_have_separate_exact_item_targets(self):
        from price_lens import price_row
        w=self.window
        self.assertEqual(w.screen_heading.text(),'On-screen items · 6')
        self.assertTrue(w.screen_heading.isVisible())
        w.rows=[]
        w.card_sightings.discard(False)
        w.render()
        self.app.processEvents()
        self.assertTrue(w.screen_heading.isHidden())
        listing=w.recent_items.rows
        record=w.recent_items.rows_by_id[1]
        bounds=listing.visualItemRect(record)
        star=price_row.star_rect(bounds).center()
        QTest.mouseClick(listing.viewport(),Qt.MouseButton.LeftButton,pos=star)
        self.app.processEvents()
        self.assertEqual(w.watchlist.ids,{1})
        self.assertIsNone(w.search_panel.selected)
        self.assertEqual(w.recent_items.watch_ids,{1})
        QTest.mouseClick(listing.viewport(),Qt.MouseButton.LeftButton,pos=star)
        self.assertFalse(w.watchlist.ids)
        self.assertIsNone(w.search_panel.selected)
        QTest.mousePress(listing.viewport(),Qt.MouseButton.LeftButton,pos=star)
        QTest.mouseRelease(listing.viewport(),Qt.MouseButton.LeftButton,pos=bounds.center())
        self.assertFalse(w.watchlist.ids)
        self.assertIsNone(w.search_panel.selected)
        QTest.mouseClick(listing.viewport(),Qt.MouseButton.LeftButton,pos=bounds.center())
        self.assertEqual(w.search_panel.selected.game_id,1)
        self.assertEqual(w.search_panel.selection_source,'recent')

    def test_paused_rows_keep_market_and_ask_aligned_without_repeating_pause(self):
        w=self.window
        now=time.time()
        w.service.deliver_quote(1,Quote(1,101,now,now,22,'MesoWatch','','24h'))
        card=next(iter(w.card_views.values()))
        self.assertEqual(card.fields['status'].text(),'<1% below')
        w.pause()
        self.app.processEvents()
        self.assertEqual(card.store_caption.text(),'Last seen price')
        self.assertLess(card.fields['store'].x()-card.store_caption.geometry().right(),10)
        self.assertNotIn('Paused',card.fields['status'].text())
        self.assertTrue(card.fields['market'].alignment() & Qt.AlignmentFlag.AlignRight)
        self.assertEqual(card.height(),60)

    def test_different_asks_even_if_rounded_alike_keep_their_own_cards(self):
        w=self.window
        for row in w.rows:row['price']=dict(quantity=1,mesos=100)
        w.rows[1]['price']=dict(quantity=10,mesos=1001)
        w.rows[2]['price']=dict(quantity=1,mesos=120)
        w.render();self.app.processEvents()
        self.assertEqual(len(w.card_views),3)
        self.assertEqual(len(w.overlay.rows),6)

    def test_live_shop_has_room_for_six_offers_and_still_exposes_sale_details(self):
        w=self.window
        w.resize(520,944)
        w.reader.image=QImage(w.screens[0].geometry().size(),QImage.Format.Format_RGBA8888)
        w.session_available=True
        now=time.time()
        w.service.deliver_quote(1,Quote(1,1000,now,now-120,20,'MesoWatch','','24h'))
        w.update_capture_controls()
        self.app.processEvents()
        self.assertEqual(len(w.card_views),6)
        for card in w.card_views.values():
            self.assertLessEqual(card.height(),75)
            self.assertLessEqual(card.geometry().bottom(),w.scroll.viewport().height())
            self.assertIn('observed sale',card.fields['market'].toolTip())
            self.assertTrue(card.fields['recent'].isHidden())

    def test_switch_uses_the_available_height_at_both_supported_widths(self):
        w=self.window;self.select()
        for width in (460,520):
            w.resize(width,840);self.app.processEvents()
            self.assertTrue(w.scroll.isHidden());self.assertTrue(w.onscreen_button.isVisible())
            self.click_switch()
            self.assertTrue(w.search_panel.detail_scroll.isHidden());self.assertFalse(w.scroll.isHidden())
            expected=w.price_content.height()
            self.assertGreater(w.scroll.viewport().height(),250)
            self.assertGreaterEqual(w.scroll.height(),expected-2)
            self.assertGreater(w.scroll.verticalScrollBar().maximum(),0)
            self.assertTrue(w.onscreen_button.isHidden())
            self.reopen()

    def test_selection_subtab_and_both_scroll_positions_survive_the_round_trip(self):
        w=self.window
        # Keep both scroll positions reachable with the new compact offer rows.
        w.scroll.widget().setMinimumHeight(1200)
        self.app.processEvents()
        self.assertGreaterEqual(w.scroll.verticalScrollBar().maximum(),210)
        w.scroll.verticalScrollBar().setValue(140);card=self.select()
        card.tabs.setCurrentIndex(1)
        w.search_panel.detail.setMinimumHeight(1200);self.app.processEvents()
        w.search_panel.detail_scroll.verticalScrollBar().setValue(120)
        self.assertEqual(w.search_panel.detail_scroll.verticalScrollBar().value(),120)
        self.click_switch()
        self.assertEqual(w.scroll.verticalScrollBar().value(),140)
        w.scroll.verticalScrollBar().setValue(210)
        self.reopen()
        self.assertIs(w.search_panel.price_view,card);self.assertEqual(card.tabs.currentIndex(),1)
        self.assertEqual(w.search_panel.detail_scroll.verticalScrollBar().value(),120)
        self.click_switch();self.assertEqual(w.scroll.verticalScrollBar().value(),210)

    def test_prices_update_while_the_selected_card_is_retained_out_of_view(self):
        w=self.window;card=self.select();self.click_switch()
        quote=Quote(1,123456,time.time(),time.time(),10,'Test','','24h')
        w.service.deliver_quote(1,quote);self.app.processEvents()
        self.assertEqual(w.price_content.pane,'screen');self.assertIs(w.search_panel.price_view,card)
        self.reopen();self.assertIn('123,456',card.fields['market'].text())

    def test_clicking_a_listing_returns_to_details_even_for_the_same_item(self):
        w=self.window;card=self.select();self.click_switch()
        w.search_panel.select_observed(w.catalog.by_id[1],w.rows[0]);self.app.processEvents()
        self.assertEqual(w.price_content.pane,'detail');self.assertIs(w.search_panel.price_view,card)

    def test_a_different_item_opens_at_the_top_instead_of_inheriting_the_old_position(self):
        w=self.window;self.select();w.search_panel.detail.setMinimumHeight(1200);self.app.processEvents()
        w.search_panel.detail_scroll.verticalScrollBar().setValue(160);self.click_switch()
        w.on_catalog(Catalog({'items':[{'id':1,'name':'Example Hat'},{'id':2,'name':'Example Cape'}]}))
        w.search_panel.select_observed(w.catalog.by_id[2],{'name':'Example Cape'});self.app.processEvents()
        self.assertEqual(w.price_content.pane,'detail')
        self.assertEqual(w.search_panel.detail_scroll.verticalScrollBar().value(),0)

    def test_closed_shop_and_main_tab_changes_do_not_restore_a_return_button(self):
        w=self.window;card=self.select();self.click_switch()
        w.rows=[];w.shop_open=False;w.render();self.app.processEvents()
        self.assertTrue(w.onscreen_button.isHidden())
        w.tabs.setCurrentIndex(w.exp_tab_index);w.tabs.setCurrentIndex(0);self.app.processEvents()
        self.assertEqual(w.price_content.pane,'screen')
        w.search_panel.choose_first();self.app.processEvents();self.assertIs(w.search_panel.price_view,card)
        self.assertEqual(w.price_content.pane,'detail')

    def test_clicking_the_same_search_result_reopens_it_without_a_return_button(self):
        w=self.window;card=self.select();p=w.search_panel;self.click_switch()
        p.find_items();self.app.processEvents()
        item=p.results.item(0);QTest.mouseClick(p.results.viewport(),Qt.MouseButton.LeftButton,pos=p.results.visualItemRect(item).center())
        self.app.processEvents()
        self.assertIs(p.price_view,card);self.assertEqual(w.price_content.pane,'detail')

    def test_search_without_a_selection_keeps_navigation_at_the_top(self):
        w=self.window;p=w.search_panel;p.query.setText('No matching item');p.timer.stop();p.find_items()
        self.app.processEvents()
        self.assertIsNone(w.price_content.pane);self.assertTrue(w.onscreen_button.isVisible())
        self.assertEqual(w.onscreen_button.y(),0)

    def test_a_new_search_selection_requests_its_image_before_the_view_is_shown(self):
        w=self.window;w.rows=[];w.tooltip_result=None;w.render()
        p=w.search_panel;p.query.setText('Example Hat');p.choose_first();self.app.processEvents()
        self.assertIn(1,[item.game_id for item in w.thumbnails.items])

    def test_editing_a_query_returns_from_the_list_to_search_results(self):
        w=self.window;p=w.search_panel
        p.query.setText('Exam');p.timer.stop();p.find_items();self.app.processEvents();self.click_switch()
        self.assertEqual(w.price_content.pane,'screen');self.assertIsNone(p.selected)
        p.query.setText('Example H');p.timer.stop();p.find_items();self.app.processEvents()
        self.assertIsNone(w.price_content.pane);self.assertFalse(w.onscreen_button.isChecked())

    def test_top_movers_uses_saved_periods_and_opens_a_normal_item_card(self):
        w = self.window
        panel = w.top_movers
        w.resize(460, 840)
        cache = Cache(Path(self.exp_directory.name) / 'movers.sqlite')
        store = SnapshotStore(cache)
        now = time.time() - 60
        day, week = PERIODS
        feed = archive_feed(*(publication(stamp, [(1, 'Example Hat', price)], sales=20)
                              for stamp, price in ((now - week, 200_000), (now - day, 80_000), (now, 120_000))))
        store.adopt(store.prepare_archive(feed, now + 60))
        panel.set_source(store, w.search_panel.catalog)
        self.assertIsNone(panel.job.future)
        w.movers_button.click()
        self.wait_movers()
        self.assertEqual(w.price_routes.currentIndex(),1)
        self.assertFalse(w.search_panel.results_area.isVisible())
        self.assertFalse(w.search_panel.watched_items.isVisible())
        self.assertFalse(w.scroll.isVisible())
        self.assertEqual(panel.list.item(0).data(MOVE_ROLE).percent, 50)
        self.assertEqual(panel.list.horizontalScrollBar().maximum(), 0)
        panel.period.button(week).click()
        self.assertIn('No gainers', panel.empty.text())
        panel.direction.button(1).click()
        move = panel.list.item(0).data(MOVE_ROLE)
        self.assertEqual((move.price, move.change, move.percent), (120_000, -80_000, -40))
        QTest.mouseClick(panel.list.viewport(), Qt.MouseButton.LeftButton,
                         pos=panel.list.visualItemRect(panel.list.item(0)).center())
        self.assertEqual(w.search_panel.selected.game_id, move.item.game_id)
        self.assertEqual(w.price_content.pane, 'detail')
        self.assertTrue(w.search_panel.price_view.isVisible())
        self.assertFalse(panel.active)
        self.assertTrue(w.price_content.movers_back.isVisible())
        QTest.mouseClick(w.price_content.movers_back,Qt.MouseButton.LeftButton)
        self.assertTrue(w.movers_button.isChecked())
        self.assertEqual((panel.period.checkedId(), panel.direction.checkedId()), (week, 1))
        w.search_panel.query.setText('New search')
        self.assertFalse(w.movers_button.isChecked())
        self.assertFalse(panel.active)

    def test_movers_slides_the_whole_prices_body_and_reverses_without_jumping(self):
        w=self.window
        watch=w.search_panel.watched_items
        w.watchlist.toggle(w.catalog.by_id[1]);watch.set_expanded(True)
        self.app.processEvents()
        for width in (460,520):
            w.resize(width,840);self.app.processEvents()
            routes=w.price_routes
            body=routes.geometry()
            watch_position=watch.pos()
            self.app.setProperty('reduceMotion',False)
            before=w.regular_prices.grab().toImage()
            w.movers_button.click()
            routes.animation.pause();routes.animation.setCurrentTime(57);self.app.processEvents()
            self.assertTrue(routes.sliding)
            self.assertEqual(routes.geometry(),body)
            self.assertEqual(routes.surface.pictures[0].toImage(),before)
            self.assertEqual(watch.pos(),watch_position)
            position=routes.scroll
            w.movers_button.click()
            routes.animation.pause()
            self.assertAlmostEqual(routes.scroll,position,places=5)
            self.assertEqual(routes.geometry(),body)
            self.assertTrue(watch.expanded)
            routes.finish_slide()
            self.assertIsNone(routes.surface)
            self.assertEqual(watch.pos(),watch_position)
            self.assertFalse(w.top_movers.isVisible())
            self.app.setProperty('reduceMotion',True)

    def test_typing_from_movers_uses_the_prices_route_without_losing_focus(self):
        w=self.window
        w.movers_button.click()
        self.app.setProperty('reduceMotion',False)
        w.search_panel.query.setFocus()
        w.search_panel.query.setText('Example')
        w.search_panel.timer.stop()
        w.search_panel.find_items()
        self.assertTrue(w.price_routes.sliding)
        self.assertEqual(w.price_routes.currentIndex(),0)
        self.assertTrue(w.search_panel.query.hasFocus())
        w.price_routes.finish_slide()

    def test_importing_the_first_shared_date_updates_top_movers_even_with_a_cached_price(self):
        w = self.window
        panel = w.top_movers
        cache = Cache(Path(self.exp_directory.name) / 'bootstrap.sqlite')
        store = SnapshotStore(cache)
        now = time.time() - 60
        document = publication(now, [(1, 'Example Hat', 80)])
        store.save(document, now + 60)
        panel.set_source(store, w.search_panel.catalog)
        w.movers_button.click()
        self.wait_movers()
        self.assertIn('shared market archive', panel.empty.text())
        store.adopt(store.prepare_archive(archive_feed(document), now + 90))
        panel.set_source(store, w.search_panel.catalog)
        self.wait_movers()
        self.assertEqual(panel.report.earliest_at, store.meta['published_at'])
        self.assertIn('First saved prices', panel.status.text())

    def test_departing_prices_page_releases_external_image_demand_while_still_sliding(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False)
        w.tabs.setCurrentIndex(w.exp_tab_index);w.tabs.animation.pause()
        self.assertTrue(w.prices_page.isVisible())
        self.assertEqual(w.price_reference_demand(),[])

    def test_departing_prices_snapshot_contains_the_open_card(self):
        w=self.window;self.select();self.app.processEvents()
        before=w.prices_page.grab().toImage();self.app.setProperty('reduceMotion',False)
        w.tabs.setCurrentIndex(w.exp_tab_index);w.tabs.animation.pause()
        self.assertEqual(w.tabs.surface.pictures[0].toImage(),before)

    def test_view_replacement_retains_the_full_animation_and_handles_rapid_return(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False)
        self.click_switch();frame=w.price_content.outgoing
        self.assertIsNotNone(frame);self.assertEqual(w.price_content.animation.duration(),130)
        w.price_content.animation.pause();w.price_content.animation.setCurrentTime(60)
        self.reopen()
        self.assertEqual(w.price_content.pane,'detail');self.assertIsNotNone(w.price_content.outgoing)
        w.price_content.finish();self.assertTrue(w.scroll.isHidden())

    def test_list_and_details_slide_apart_instead_of_blending_their_text(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False)
        self.click_switch();area=w.price_content;area.animation.pause();frame=area.outgoing
        self.assertEqual(frame.direction,-1);self.assertEqual(area.animation.duration(),130)
        # The half-way view consists of two disjoint crops, with no overlapping
        # text alpha layers or morph of one card across unrelated listing rows.
        frame.progress=.5;actual=frame.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        before=frame.before.toImage().convertToFormat(QImage.Format.Format_RGBA8888);after=frame.after.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        split=actual.width()//2
        self.assertEqual(actual.copy(0,0,split,actual.height()),after.copy(after.width()-split,0,split,actual.height()))
        self.assertEqual(actual.copy(split,0,actual.width()-split,actual.height()),before.copy(0,0,actual.width()-split,actual.height()))

    def test_live_text_updates_refresh_the_incoming_view_without_restarting_it(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False)
        self.click_switch();area=w.price_content;area.animation.pause();area.animation.setCurrentTime(60)
        frame=area.outgoing;before=frame.before.toImage();old=frame.after.toImage()
        title=next(label for label in w.scroll.findChildren(MotionLabel) if label.isVisible() and label.text())
        title.setText('Updated visible item data')
        title.animation.stop();title.alpha=1.;self.app.processEvents()
        self.assertIs(area.outgoing,frame);self.assertEqual(area.animation.currentTime(),60)
        self.assertEqual(frame.before.toImage(),before);self.assertNotEqual(frame.after.toImage(),old)
        frame.progress=1.;predicted=frame.grab().toImage();area.finish();self.app.processEvents()
        self.assertEqual(predicted.convertToFormat(QImage.Format.Format_RGBA8888),area.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888))

    def test_view_transition_releases_its_observers_and_refresh_timer(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False);self.click_switch()
        area=w.price_content;self.assertTrue(area.destination_nodes)
        nodes=tuple(area.destination_nodes);area.queue_refresh();area.finish()
        self.assertFalse(area.destination_nodes);self.assertFalse(area.refresh_timer.isActive())
        self.assertTrue(all(not any(ref() is area for ref in getattr(node,'_motion_surfaces',())) for node in nodes))

    def test_live_controls_follow_their_visible_slide_and_restore_the_layout(self):
        w=self.window;self.select();self.app.setProperty('reduceMotion',False);self.click_switch()
        area=w.price_content;area.animation.pause();area.animation.setCurrentTime(65)
        base=area.route_positions[w.scroll];offset=round(-area.width()*(1-float(area.animation.currentValue())))
        self.assertEqual(w.scroll.x(),base.x()+offset);self.assertFalse(area.layout().isEnabled())
        position=w.scroll.pos();area.queue_refresh();self.app.processEvents()
        self.assertEqual(w.scroll.pos(),position)
        area.finish();self.assertEqual(w.scroll.geometry(),base)
        self.assertTrue(area.layout().isEnabled());self.assertFalse(area.route_positions)


if __name__=='__main__':unittest.main()
