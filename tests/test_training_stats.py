"""Training timeline, display, history migration and rate policy. Offline only."""
import json
from contextlib import closing
from dataclasses import asdict,replace
from datetime import datetime,timedelta
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt

from price_lens.domain import Catalog,Item,Quote
from price_lens.experience import Run,SessionHistory
from price_lens.experience_ui import ExperiencePanel
from price_lens.mesos import PickupTracker,ItemReceipt
from price_lens.training_comparison import excluded,compare_maps
from price_lens.training_stats import (Timeline,series,summarize,sessions,period_rows,
    loot_values,EXP,PCT,MESO,ITEMS,MAX_POINTS)
from price_lens.training_views import rate_for
from test_experience import payload


def sample(**fields):
    run=Run('abc',1,'Player','Archer','Forest','',32,32,seconds=300,session_seconds=300,
            exp=2000,progress=1,mesos=150,meso_basis='pickups',meso_seconds=300)
    return replace(run,**fields)


class SummaryTests(unittest.TestCase):
    def test_weighted_measurements_and_grouped_sessions(self):
        a=sample(session_id='one',raw_exp_seconds=200)
        b=sample(id='b',started=2,seconds=600,session_seconds=650,session_id='one',exp=5000,
                 meso_basis='wallet',mesos=98410,end_level=33,map_name='Field')
        rows=[asdict(b),asdict(a)]
        total=summarize(rows)
        self.assertEqual(rate_for(total,EXP),31500)
        self.assertEqual(rate_for(total,MESO),1800)
        self.assertEqual(rate_for(total,PCT),8)
        self.assertEqual(total['levels'],1)
        self.assertEqual(len(sessions(rows)),1)
        self.assertEqual(len(sessions([dict(row,session_id='') for row in rows])),2)
        self.assertEqual(sessions(rows)[0]['session_seconds'],950)

    def test_period_uses_local_calendar(self):
        now=datetime(2026,12,27,13)
        rows=[dict(started=(now-timedelta(days=i)).timestamp()) for i in range(40)]
        for days in (1,7,30,0):
            self.assertEqual(len(period_rows(rows,days,now)),days or 40)

    def test_map_eligibility_uses_measured_time_and_preserves_levels(self):
        r=asdict(sample(gaps=9,session_seconds=330))
        self.assertFalse(excluded(r,False))
        for change in (dict(seconds=299),dict(session_seconds=334),dict(session_seconds=None),
                       dict(end_level=33),dict(map_name='Unlabelled map')):
            self.assertTrue(excluded(dict(r,**change),False))
        self.assertTrue(excluded(dict(r,raw_exp_seconds=275),True))
        self.assertEqual(len(compare_maps([r,dict(r,character='Other')])),2)

    def test_best_sustained_and_gaps(self):
        run=sample(seconds=0,exp=0,progress=0)
        track=Timeline();pickup=PickupTracker()
        pickup.segment_observed=True
        receipt=ItemReceipt('Shell','etc',2)
        for t in range(10,611,10):
            pickup.seconds=run.seconds=t
            pickup.record_item(receipt)
            pickup.segment_gain+=10
            run.exp+=100 if t<=300 else 50
            run.progress+=.05
            if t==310:run.gaps=1
            if t==500:run.end_level=33
            track.sample(run,pickup)
        data=track.live(run,pickup)
        curve=series(data,EXP)
        self.assertEqual(curve.best,36000)
        self.assertEqual(curve.recent,18000)
        self.assertEqual(curve.markers,[(500,'Lv. 33')])
        self.assertIsNone(curve.points[30][1])
        self.assertEqual(series(data,MESO).recent,3600)
        self.assertEqual(series(data,ITEMS,item=receipt.identity,cumulative=True).points[-1][1],122)
        self.assertEqual(series(data,ITEMS,item=('etc','other')).recent,0)

    def test_retention_and_reopen_keep_deltas_without_duplicate_receipts(self):
        track=Timeline();pickup=PickupTracker();pickup.segment_observed=True
        run=sample()
        for i in range(1,MAX_POINTS+5):
            pickup.seconds=run.seconds=i*10
            pickup.record_item(ItemReceipt('Shell','etc',1))
            track.sample(run,pickup)
        track.finish(run,pickup)
        self.assertLess(len(run._timeline['points']),MAX_POINTS)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'sessions.sqlite'
            history=SessionHistory(path)
            history.save(run);history.save(run)
            row,data=SessionHistory(path).details([run.id])[0]
            self.assertEqual(row['session_id'],track.identity)
            self.assertNotIn('_timeline',row)
            curve=series([(run.map_name,32,data)],ITEMS,item=('etc','shell'),cumulative=True)
            self.assertEqual(curve.points[-1][1],MAX_POINTS+4)

    def test_legacy_database_has_no_invented_points(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'sessions.sqlite'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('create table exp_sessions(id text primary key,started real,payload text not null)')
                db.execute("insert into exp_sessions values('abc',1,?)",(json.dumps(asdict(sample())),))
            history=SessionHistory(path)
            self.assertIsNone(history.details(['abc'])[0][1])
            self.assertEqual(history.rows()[0]['exp'],2000)

    def test_loot_estimate_never_mixes_units_or_stale_values(self):
        now=time.time();item=Item(4000025,'Ligator Skin')
        quote=Quote(item.game_id,111,now,now,4,'fixture','','')
        receipts=[ItemReceipt('Ligator Skin','etc',5)]
        def check(it,price):
            return loot_values(receipts,lambda r:it,lambda i:price,
                               {it.game_id:(it,{'price':31})},now)[0][1:]
        self.assertEqual(check(item,quote),(155,555))
        self.assertEqual(check(item,replace(quote,game_id=2)),(155,None))
        self.assertEqual(check(item,replace(quote,valid_until=now-1)),(155,None))
        self.assertEqual(check(replace(item,per_set=True),quote),(None,None))


class LiveStatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now=time.monotonic()
        self.enterContext(patch('price_lens.experience_ui.time.monotonic',side_effect=lambda:self.now))
        self.old=self.app.property('reduceMotion')
        self.app.setProperty('reduceMotion',True)
        self.addCleanup(self.app.setProperty,'reduceMotion',self.old)
        p=self.panel=ExperiencePanel(Path(self.tmp.name)/'data.sqlite')
        self.addCleanup(p.close)
        self.addCleanup(p.close_session)
        p.resize(460,660);p.show()
        p.set_connected(True);p.start()

    def feed(self,seconds,exp,place='Forest'):
        self.now+=seconds
        self.panel.feed(dict(atMs=int(self.now*1000),experience={
            **payload(exp,total=10000), 'mapRead':True,'map':{'map':place}}))

    def test_live_rates_pause_and_new_session(self):
        p=self.panel
        for t in range(0,401,4):self.feed(4,1000+min(t,100)*10+t)
        v=p.numeric_values()
        self.assertAlmostEqual(v['window']['exp_hour'],3600)
        self.assertAlmostEqual(v['session']['exp_hour'],12600)
        p.set_display('raw')
        self.assertIn('12,600',p.rate.text())
        self.assertIn('3,600',p.hour_rate.text())
        p.overlay_pace='session'
        self.assertIn('12,600',p.overlay_rows()[0]['metrics'][2][1])
        p.overlay_pace='both'
        self.assertEqual(p.overlay_rows()[0]['average'],'12,600')
        s=p.views.stats
        self.assertTrue(s.graph.points)
        p.toggle_pause();self.now+=600;p.refresh()
        self.assertEqual(p.elapsed.text(),'06:44')
        self.assertEqual(p.numeric_values()['session']['exp_hour'],12600)
        first=p.timeline.identity
        p.stop();p.start()
        self.assertNotEqual(p.timeline.identity,first)
        self.assertFalse(s.parts)
        self.assertFalse(p.timeline.finished)

    def test_multi_map_history_and_target(self):
        p=self.panel
        for i in range(31):self.feed(2,2000+10*i,'Forest' if i<16 else 'Street')
        p.mesos.segment_observed=p.mesos.observed=True
        p.mesos.record_item(ItemReceipt('Shell','etc',5))
        p.numeric_snapshot=None;p.refresh()
        s=p.views.stats
        p.items_button.click()
        p.views.loot.goal.setText('Shell');p.views.loot.quantity.setValue(5)
        self.assertIn('Target reached',p.views.loot.target_status.text())
        self.assertEqual(len(s.parts),2)
        p.stop()
        self.assertEqual(len(p.history.rows()),2)
        p.history_button.click()
        self.assertEqual(p.table.rowCount(),1)
        p.views.open_index(0)
        self.assertTrue(p.views.details.map_picker.isVisible())
        self.assertEqual(len(p.views.details.data),2)
        p.views.details.map_picker.setCurrentIndex(2)
        s=p.views.details.plot
        self.assertEqual(s.total['item_quantity'],5)
        self.assertEqual(s.receipts[0].name,'Shell')
        s.metrics.button(ITEMS).click();s.item.setCurrentIndex(1)
        s.mode.setCurrentIndex(1)
        self.assertEqual(s.graph.points[-1][1],5)

    def test_inline_sections_preserve_graph_and_have_no_nested_scrollbars(self):
        from PySide6.QtWidgets import QDialog
        p=self.panel
        for i in range(12):p.history.save(sample(id=str(i),started=600*i))
        for i in range(10):p.mesos.record_item(ItemReceipt('Ore '+str(i),'etc',1))
        p.refresh_history()
        p.items_button.click()
        self.app.processEvents()
        self.assertTrue(p.pickup_details.isVisible())
        self.assertEqual(p.pickup_details.table.verticalScrollBar().maximum(),0)
        self.assertTrue(p.pickup_details.table.isRowHidden(7))
        p.pickup_details.pages.next.click()
        self.assertFalse(p.pickup_details.table.isRowHidden(7))
        p.history_button.click()
        self.app.processEvents()
        self.assertFalse(p.pickup_details.isVisible())
        self.assertTrue(p.table.isVisible())
        self.assertEqual(p.table.verticalScrollBar().maximum(),0)
        self.assertTrue(p.table.isRowHidden(5))
        p.views.pages.next.click()
        self.assertFalse(p.table.isRowHidden(5))
        p.views.open_index(5)
        self.assertTrue(p.views.details.isVisible())
        p.compare_button.click()
        self.app.processEvents()
        self.assertFalse(p.history_button.isChecked())
        self.assertEqual(len(p.views.map_rows),1)
        p.compare_button.click()
        self.assertTrue(p.views.stats.graph.isVisible())
        self.assertFalse(p.findChildren(QDialog))
