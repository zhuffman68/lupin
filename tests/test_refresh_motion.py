"""Visible operation feedback with one timer and no new data requests."""
import time
import unittest
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QSettings
from price_lens.watchlist import Watchlist
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from price_lens.refresh_ui import RefreshButton
from price_lens.price_widgets import PriceCard
from price_lens.domain import Item,Quote
from price_lens.sale_history_widgets import SaleChart
import test_market_listings as listings
from test_shop_detail import seller_document


class RefreshMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.original=self.app.property('reduceMotion')
        self.app.setProperty('reduceMotion',False)
        self.button=RefreshButton('Refresh market')
        self.motion=self.button.motion
        self.button.show()
        self.app.processEvents()

    def tearDown(self):
        self.button.close()
        self.button.deleteLater()
        self.app.setProperty('reduceMotion',self.original)
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)

    def test_quick_refresh_stays_quiet_and_long_refresh_keeps_button_geometry(self):
        initial=self.button.sizeHint()
        motion=self.motion
        motion.set_busy(True)
        motion.set_busy(False)
        self.assertFalse(motion.timer.isActive())
        self.assertEqual(motion.state,'idle')
        motion.set_busy(True)
        self.button.setEnabled(False)
        QTest.qWait(200)
        self.assertEqual(motion.state,'busy')
        self.assertEqual(motion.animation.duration(),900)
        self.assertEqual(motion.animation.state(),motion.animation.State.Running)
        frame=self.button.grab().toImage()
        motion.set_busy(True)
        motion.animation.setCurrentTime(530)
        self.assertNotEqual(frame,self.button.grab().toImage())
        motion.set_busy(False)
        self.assertEqual(motion.state,'success')
        motion.set_busy(True)
        QTest.qWait(195)
        motion.set_busy(False,failed=True)
        self.assertEqual(motion.state,'error')
        self.assertEqual(self.button.sizeHint(),initial)
        QTest.qWait(1350)
        self.assertFalse(motion.timer.isActive())
        self.assertEqual(motion.state,'idle')

    def test_hide_minimize_cancel_and_reduce_motion_stop_work(self):
        m=self.motion
        m.set_busy(True)
        self.button.hide()
        self.assertFalse(m.timer.isActive())
        self.button.show()
        QTest.qWait(210)
        self.assertEqual(m.state,'busy')
        self.app.setProperty('reduceMotion',True)
        m.sync()
        self.assertEqual(m.animation.state(),m.animation.State.Stopped)
        self.assertEqual(m.state,'busy')
        self.app.setProperty('reduceMotion',False)
        m.sync()
        self.assertEqual(m.animation.state(),m.animation.State.Running)
        self.button.showMinimized()
        QTest.qWait(30)
        self.assertEqual(m.animation.state(),m.animation.State.Stopped)
        self.assertFalse(m.timer.isActive())
        self.button.showNormal()
        m.reset()
        self.assertEqual(m.state,'idle')
        self.assertFalse(m.timer.isActive())

    def test_chart_highlight_does_not_replace_existing_data(self):
        chart=SaleChart()
        self.addCleanup(chart.deleteLater)
        chart.resize(350,130)
        chart.show()
        self.app.processEvents()
        chart.set_series(None,0,(),'No reports')
        series=chart.series
        before=chart.grab().toImage()
        chart.activity.set_busy(True)
        QTest.qWait(210)
        chart.activity.animation.setCurrentTime(450)
        self.assertNotEqual(before,chart.grab().toImage())
        self.assertIs(chart.series,series)
        chart.hide()
        self.assertEqual(chart.activity.animation.state(),chart.activity.animation.State.Stopped)

    def test_header_aligns_the_watch_star_and_keeps_price_right_anchored(self):
        now=time.time()
        item=Item(1001,'Bronze Ore')
        data=dict(item=item,row=dict(name=item.name),quote=Quote(1001,40,now,now,1,'MesoWatch','','24h'),
                  now=now,ttl=900,hovered=True,selected=True,context_name='Etc')
        card=PriceCard(watchlist=Watchlist(QSettings('LupinTest','Refresh')),**data)
        self.addCleanup(card.deleteLater)
        card.thumbnail.show()
        card.resize(418,120);card.show();self.app.processEvents()
        def x(widget):return widget.mapTo(card,QPoint()).x()
        self.assertTrue(x(card.fields['name'])<x(card.watch_button)<x(card.fields['market']))
        self.assertLess(x(card.watch_button)-x(card.fields['name'])-card.fields['name'].width(),12)
        self.assertEqual(card.market_caption.text(),'Few reports')
        self.assertEqual(card.fields['sales'].text(),'1 sale · 24h')
        self.assertTrue(card.fields['recent'].text().startswith('Last sale '))
        edge=x(card.fields['market'])+card.fields['market'].width()
        item=Item(1002,'One-Handed Blunt Weapon Attack Scroll: Intermediate')
        data.update(item=item,row=dict(name=item.name),quote=Quote(1002,2147483647,now,now,30,'MesoWatch','','24h'))
        card.update_data(**data)
        self.app.processEvents()
        self.assertEqual(card.market_caption.text(),'Market')
        self.assertTrue(card.watch_button.isVisible())
        self.assertEqual(edge,x(card.fields['market'])+card.fields['market'].width())
        self.assertLessEqual(x(card.watch_button)+card.watch_button.width(),x(card.fields['market']))
        self.assertGreater(card.header_widget.height(),42)
        card.close()


class MarketActivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):listings.ListingWidgetTests.setUpClass()

    def test_toolbar_and_position_feedback_follow_the_visible_request(self):
        c=listings.ListingWidgetTests()
        c.setUp()
        self.addCleanup(c.tearDown)
        c.host.resize(460,420)
        w=c.panel
        c.tabs.setCurrentWidget(w)
        c.until(lambda:bool(c.fetcher.requests))
        c.app.setProperty('reduceMotion',False)
        QTest.qWait(200)
        self.assertEqual(w.refresh_button.motion.state,'busy')
        c.accept(listings.page_document(c.now,5))
        self.assertEqual(w.refresh_button.motion.state,'success')
        self.assertEqual((w.order.width(),w.channel.width()),(90,110))
        self.assertEqual(w.refresh_button.text(),'')
        self.assertTrue(w.refresh_button.accessibleName())
        v=w.listing_view
        v.toggle(0)
        QTest.qWait(230)
        self.assertEqual(v.detail.indicator.motion.state,'busy')
        c.shop_fetcher.ready.emit(seller_document())
        self.assertEqual(v.detail.indicator.motion.state,'success')
        self.assertIsNotNone(v.detail.map.pin)
        v.toggle(1)
        QTest.qWait(220)
        v.collapse()
        self.assertFalse(v.detail.indicator.motion.busy)
        self.assertEqual(v.detail.indicator.motion.state,'idle')
        c.shop_fetcher.failed.emit('test')
        self.assertEqual(c.shop_fetcher.requests,['Seller0','Seller1'])
        self.assertEqual(len(c.fetcher.requests),1)
        self.assertIsNone(v.selection)
