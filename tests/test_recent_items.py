"""Session history stays bounded and does not become a price-request queue."""
import tempfile,time,unittest
from unittest.mock import patch
from PySide6.QtCore import Qt,QCoreApplication,QEvent,QPoint,QObject
from PySide6.QtGui import QImage,QColor
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from price_lens.domain import Catalog,Item,Quote
from price_lens.recent_items import ActiveCards,RecentItems
from price_lens.motion import StableScrollArea
from PySide6.QtWidgets import QWidget,QVBoxLayout


class RecentItemsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.catalog=Catalog({'items':[dict(id=n,name=f'Item {n}') for n in range(1,121)]})
        self.page=StableScrollArea()
        self.page.resize(460,350)
        self.page.setWidgetResizable(True)
        content=QWidget()
        stack=QVBoxLayout(content)
        stack.setContentsMargins(0,0,0,0)
        self.panel=RecentItems(content,limit=100)
        stack.addWidget(self.panel)
        stack.addStretch()
        self.page.setWidget(content)
        self.panel.bind_page(self.page)
        self.page.show()
        self.app.processEvents()
        self.market=type('CachedMarket',(),{'cached':lambda this,item:None})();self.now=time.time()

    def tearDown(self):
        self.page.close();self.page.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()

    def see(self,identity):self.panel.observe([dict(name=f'Item {identity}',price=dict(mesos=1000,quantity=1))],self.catalog,self.now)

    def test_grouping_respects_set_prices_and_excludes_tooltips_and_ambiguous_items(self):
        cards=ActiveCards()
        items={1:Item(1,'Stars',per_set=True),2:Item(2,'Ore')}
        rows=[(dict(id=identity,price=dict(quantity=quantity,mesos=100)),False)
              for identity,quantity in [(1,2),(1,3),(2,2),(2,3),(None,1),(None,1)]]
        rows.extend([(dict(id=1),False),(dict(id=1),False),(dict(id=1),True)])
        self.assertEqual(cards.distinct_offers(rows,lambda r:items.get(r['id'])),[rows[0],*rows[2:]])

    def test_repeated_frames_update_one_entry_and_oldest_entries_are_evicted(self):
        for _ in range(1000):self.see(1)
        self.assertEqual(len(self.panel.entries),1)
        for identity in range(2,121):self.see(identity)
        self.assertEqual(len(self.panel.entries),100);self.assertNotIn(1,self.panel.entries)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now);self.app.processEvents()
        self.assertEqual(self.panel.rows.count(),100);self.assertLessEqual(len(self.panel.visible_items()),6)

    def test_item_remains_after_leaving_the_screen_and_click_selects_exact_identity(self):
        self.see(1);self.panel.refresh(self.market,900,self.now);self.assertTrue(self.panel.isHidden())
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now);self.app.processEvents()
        self.assertFalse(self.panel.isHidden());self.assertEqual(self.panel.rows.count(),1)
        QTest.qWait(190)
        chosen=[];self.panel.chosen.connect(chosen.append);row=self.panel.rows.item(0)
        QTest.mouseClick(self.panel.rows.viewport(),Qt.MouseButton.LeftButton,pos=self.panel.rows.visualItemRect(row).center())
        self.assertEqual(chosen[0].game_id,1)

    def test_history_is_session_only_and_clear_does_not_leave_hidden_entries(self):
        self.see(1);other=RecentItems();self.assertEqual(len(other.entries),0);other.deleteLater()
        self.panel.clear();self.assertFalse(self.panel.entries);self.assertEqual(self.panel.rows.count(),0)

    def test_retiring_a_batch_keeps_top_to_bottom_shop_order_and_one_row_per_id(self):
        self.panel.observe([dict(name=f'Item {i}') for i in (3,2,3,1)],self.catalog,self.now)
        self.panel.observe([],self.catalog,self.now+1)
        self.panel.refresh(self.market,900,self.now+1)
        self.assertEqual(list(self.panel.rows_by_id),[3,2,1])

    def test_partial_shop_and_tooltip_reads_keep_the_last_valid_asking_price(self):
        self.see(1)
        for price in (None,dict(mesos=None,quantity=1),dict(mesos=10,quantity=None)):
            self.panel.observe([dict(name='Item 1',price=price)],self.catalog,self.now+1)
            self.assertEqual(self.panel.entries[1]['price'],dict(mesos=1000,quantity=1))
        self.panel.observe([dict(name='Item 1',price=dict(mesos=1200,quantity=1))],self.catalog,self.now+2)
        self.assertEqual(self.panel.entries[1]['price']['mesos'],1200)

    def test_latest_reference_repaints_without_moving_rows_or_creating_price_requests(self):
        self.see(1);self.panel.observe([],self.catalog,self.now)
        quote=Quote(1,1000,self.now,self.now,10,'MesoWatch','','24h')
        self.market.cached=lambda item:quote;self.panel.refresh(self.market,900,self.now);row=self.panel.rows.item(0)
        quote=Quote(1,2500,self.now,self.now,20,'MesoWatch','','24h');self.panel.refresh(self.market,900,self.now)
        self.assertIs(self.panel.rows.item(0),row);self.assertEqual(row.data(Qt.ItemDataRole.UserRole+1),2500)

    def test_active_and_grace_cards_hide_only_the_duplicate_history_row(self):
        self.see(1);self.see(2)
        self.panel.observe([],self.catalog,self.now)
        self.panel.refresh(self.market,900,self.now)
        other=self.panel.rows_by_id[2]
        for observations,active in (([{'name':'Item 1'}],{1}),([],{1}),([],set())):
            self.now+=1
            self.panel.observe(observations,self.catalog,self.now,active=active)
            self.panel.refresh(self.market,900,self.now)
            self.assertIs(self.panel.rows_by_id[2],other)
            self.assertEqual(1 in self.panel.rows_by_id,not active)
            self.assertEqual(self.panel.entries[1]['price']['mesos'],1000)
        self.assertEqual(self.panel.rows.count(),2)

    def test_new_price_animation_does_not_rewind_an_unchanged_history_price(self):
        self.app.setProperty('reduceMotion',False);self.app.processEvents()
        quotes={1:Quote(1,1000,self.now,self.now,10,'MesoWatch','','24h')}
        self.market.cached=lambda item:quotes.get(item.game_id)
        self.see(1);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.animation.setCurrentTime(160)
        quotes[1]=Quote(1,2500,self.now,self.now,10,'MesoWatch','','24h')
        self.panel.refresh(self.market,900,self.now);self.panel.animation.setCurrentTime(160)
        old=self.panel.rolls[1];self.assertEqual(old.progress,1)
        quotes[2]=Quote(2,3000,self.now,self.now,10,'MesoWatch','','24h')
        self.see(2);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.animation.setCurrentTime(40)
        self.assertEqual(old.progress,1);self.assertNotIn(1,self.panel.animating)

    def test_inserted_row_fades_in_while_old_rows_slide_and_height_grows(self):
        self.app.setProperty('reduceMotion',False)
        self.see(1);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents()
        old=self.panel.rows_by_id[1];start=self.panel.rows.visualItemRect(old).top();height=self.panel.height()
        self.see(2);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        new=self.panel.rows_by_id[2]
        self.assertEqual(self.panel.rows.visualItemRect(old).top(),start);self.assertEqual(self.panel.rows.opacity(new),0)
        self.panel.geometry_animation.setCurrentTime(90)
        self.assertTrue(start<self.panel.rows.visualItemRect(old).top()<start+self.panel.rows.row_height)
        self.assertTrue(0<self.panel.rows.opacity(new)<1)
        self.assertTrue(height<self.panel.height()<height+self.panel.rows.row_height)
        self.panel.geometry_animation.setCurrentTime(180)
        self.assertEqual(self.panel.rows.visualItemRect(old).top(),start+self.panel.rows.row_height);self.assertEqual(self.panel.rows.opacity(new),1)

    def test_insertion_preserves_the_visible_scroll_anchor(self):
        for identity in range(1,9):self.see(identity)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents()
        bar=self.page.verticalScrollBar()
        self.assertGreater(bar.maximum(),100)
        bar.setValue(100)
        self.assertEqual(self.panel.rows.verticalScrollBar().maximum(),0)
        def offset(item):
            return self.panel.rows.visualItemRect(item).top()-self.panel.rows.page_rect().top()
        anchor=self.panel.rows.itemAt(QPoint(8,self.panel.rows.page_rect().top()+2))
        top=offset(anchor)
        self.see(9);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        for ms in (0,90,180):
            self.panel.geometry_animation.setCurrentTime(ms)
            self.app.processEvents()
            self.app.processEvents()
            self.assertEqual(offset(anchor),top)
        self.assertEqual(bar.value(),100+self.panel.rows.row_height)

    def test_wheel_on_a_history_row_moves_the_outer_page_only(self):
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QWheelEvent
        for identity in range(1,24):self.see(identity)
        self.panel.observe([],self.catalog,self.now)
        self.panel.refresh(self.market,900,self.now)
        self.panel.finish_geometry()
        self.app.processEvents()
        view=self.panel.rows.viewport()
        point=QPoint(20,25)
        event=QWheelEvent(QPointF(point),QPointF(view.mapToGlobal(point)),QPoint(),QPoint(0,-120),
                          Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.NoScrollPhase,False)
        self.app.sendEvent(view,event)
        QTest.qWait(160)
        self.assertGreater(self.page.verticalScrollBar().value(),0)
        self.assertEqual(self.panel.rows.verticalScrollBar().maximum(),0)
        self.assertEqual(self.panel.rows.verticalScrollBar().value(),0)
        self.assertFalse(self.panel.rows.verticalScrollBar().isVisible())

    def test_active_card_height_can_change_above_scrolled_history(self):
        stack=self.page.widget().layout()
        cards=QWidget()
        cards.setFixedHeight(80)
        stack.insertWidget(0,cards)
        for identity in range(1,24):self.see(identity)
        self.panel.observe([],self.catalog,self.now)
        self.panel.refresh(self.market,900,self.now)
        self.panel.finish_geometry()
        QTest.qWait(20)
        bar=self.page.verticalScrollBar()
        bar.setValue(375)
        QTest.qWait(20)
        first=self.panel.visible_items()[0]
        cards.setFixedHeight(200)
        QTest.qWait(20)
        self.assertEqual(bar.value(),495)
        self.assertEqual(first,self.panel.visible_items()[0])

    def test_reference_refresh_does_not_restart_row_motion_and_number_repaints_are_local(self):
        self.app.setProperty('reduceMotion',False)
        for identity in range(1,7):self.see(identity)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(70)
        quote=Quote(6,2000,self.now,self.now,10,'MesoWatch','','24h')
        self.market.cached=lambda item:quote if item.game_id==6 else None
        self.panel.refresh(self.market,900,self.now)
        self.assertEqual(self.panel.geometry_animation.currentTime(),70)
        self.panel.geometry_animation.setCurrentTime(180);self.panel.animation.setCurrentTime(160);self.app.processEvents()
        regions=[]
        class Paints(QObject):
            def eventFilter(self,watched,event):
                if event.type()==QEvent.Type.Paint:regions.append(event.region().boundingRect())
                return False
        observer=Paints(self.panel);self.panel.rows.viewport().installEventFilter(observer)
        self.panel.animating={6};self.panel.advance(.5);self.app.processEvents()
        self.assertTrue(regions)
        self.assertTrue(all(rect.height()<=self.panel.rows.row_height for rect in regions),regions)

    def test_reduced_motion_settles_an_in_progress_history_insertion(self):
        self.app.setProperty('reduceMotion',False);self.see(1)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(50);self.assertTrue(self.panel.rows.motion)
        self.app.setProperty('reduceMotion',True);self.panel.advance_geometry(.5)
        self.assertFalse(self.panel.rows.motion);self.assertEqual(self.panel.rows.height(),self.panel.rows.row_height+2)
        self.app.setProperty('reduceMotion',False)

    def test_new_history_row_reuses_existing_visuals_while_the_rows_move(self):
        self.app.setProperty('reduceMotion',False)
        self.see(1);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents()
        old=self.panel.rows_by_id[1];delegate=self.panel.rows.itemDelegate()
        self.panel.rows.viewport().repaint()
        with patch.object(delegate,'paint',wraps=delegate.paint) as paint:
            self.see(2);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
            for ms in (40,90,140,180):
                self.panel.geometry_animation.setCurrentTime(ms);self.app.processEvents();self.panel.rows.viewport().repaint()
            painted={call.args[2].data(Qt.ItemDataRole.UserRole)['item'].game_id for call in paint.call_args_list}
        self.assertIs(self.panel.rows_by_id[1],old)
        self.assertIn(2,painted);self.assertNotIn(1,painted)

    def test_a_new_active_overlay_does_not_redraw_unchanged_history_content(self):
        self.app.setProperty('reduceMotion',False)
        self.see(1);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents();self.panel.rows.viewport().repaint()
        delegate=self.panel.rows.itemDelegate();old=self.panel.rows_by_id[1]
        with patch.object(delegate,'paint',wraps=delegate.paint) as paint:
            self.see(2);self.panel.refresh(self.market,900,self.now)
            # A sibling active card growing can invalidate the history viewport.
            # Its existing row must still reuse its content, not redraw the text.
            self.panel.rows.viewport().repaint()
        self.assertEqual(self.panel.rows.count(),1);self.assertIs(self.panel.rows_by_id[1],old)
        paint.assert_not_called()

    def test_reference_change_repaints_only_its_own_history_row(self):
        self.app.setProperty('reduceMotion',False)
        for identity in (1,2):self.see(identity)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents();self.panel.rows.viewport().repaint()
        delegate=self.panel.rows.itemDelegate()
        quote=Quote(1,3000,self.now,self.now,10,'MesoWatch','','24h')
        self.market.cached=lambda item:quote if item.game_id==1 else None
        with patch.object(delegate,'paint',wraps=delegate.paint) as paint:
            self.panel.refresh(self.market,900,self.now)
            self.panel.animation.setCurrentTime(80);self.app.processEvents();self.panel.rows.viewport().repaint()
            painted={call.args[2].data(Qt.ItemDataRole.UserRole)['item'].game_id for call in paint.call_args_list}
        self.assertEqual(painted,{1})

    def test_a_late_thumbnail_repaints_only_its_own_history_row(self):
        self.app.setProperty('reduceMotion',False)
        for identity in (1,2):self.see(identity)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents();self.panel.rows.viewport().repaint()
        delegate=self.panel.rows.itemDelegate();image=QImage(30,30,QImage.Format.Format_ARGB32);image.fill(QColor('red'))
        with patch.object(delegate,'paint',wraps=delegate.paint) as paint:
            self.panel.set_image(1,image);self.app.processEvents();self.panel.rows.viewport().repaint()
            painted={call.args[2].data(Qt.ItemDataRole.UserRole)['item'].game_id for call in paint.call_args_list}
        self.assertEqual(painted,{1})
        self.assertEqual(self.panel.rows_by_id[1].icon().pixmap(30,30).toImage().pixelColor(15,15),QColor('red'))

    def test_interrupted_insertion_keeps_the_previous_rows_current_opacity(self):
        self.app.setProperty('reduceMotion',False)
        self.see(1);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents()
        self.see(2);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(60)
        row=self.panel.rows_by_id[2];before=self.panel.rows.visualItemRect(row);opacity=self.panel.rows.opacity(row)
        self.assertTrue(0<opacity<1)
        self.see(3);self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.assertEqual(self.panel.rows.visualItemRect(row),before)
        self.assertAlmostEqual(self.panel.rows.opacity(row),opacity)
        self.panel.geometry_animation.setCurrentTime(180)
        self.assertEqual(self.panel.rows.opacity(row),1)

    def test_history_visual_cache_is_bounded_to_viewport_neighbors(self):
        self.app.setProperty('reduceMotion',False)
        for identity in range(1,101):self.see(identity)
        self.panel.observe([],self.catalog,self.now);self.panel.refresh(self.market,900,self.now)
        self.panel.geometry_animation.setCurrentTime(180);self.app.processEvents()
        bar=self.page.verticalScrollBar()
        for position in (0,bar.maximum()//2,bar.maximum(),0):
            bar.setValue(position);self.app.processEvents();self.panel.rows.viewport().repaint()
            self.assertLessEqual(len(self.panel.rows.pixels),10)
        self.assertEqual(self.panel.rows.count(),100)
        self.panel.clear();self.assertFalse(self.panel.rows.pixels)
