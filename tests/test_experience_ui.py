"""Explicit EXP tracking, rate units and history; no OS capture or network."""
import csv
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from PySide6.QtCore import QCoreApplication,QEvent,QObject,Qt,Signal
from PySide6.QtGui import QColor,QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from price_lens.domain import Catalog, Item
from price_lens.experience_ui import ExperiencePanel
from price_lens.experience_widgets import LatestPickup
from price_lens.mesos import ItemReceipt
from price_lens.thumbnails import source_url
from test_experience import payload
from test_pickup_arrivals import loot, packet


class PickupMedia(QObject):
    ready = Signal(str)

    def __init__(self):
        super().__init__()
        self.scopes = {}
        self.images = {}

    def observe(self, urls, *, owner):
        self.scopes[owner] = tuple(urls)

    def image(self, url, *, scoped=False):
        return self.images.get(url, QImage())


class ExperienceUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.panel = ExperiencePanel(Path(self.directory.name)/"sessions.sqlite")
        self.now = time.monotonic()
        self.clock = patch("price_lens.experience_ui.time.monotonic",lambda:self.now)
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        self.panel.close_session()
        self.panel.deleteLater()
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.directory.cleanup()

    def feed(self, exp, seconds=0):
        self.now += seconds
        self.panel.feed({"atMs":int(self.now*1000),"experience":payload(exp)})

    def test_startup_is_stopped_until_explicit_start(self):
        self.panel.set_connected(True);self.feed(2000)
        self.assertIsNone(self.panel.tracker.run)
        self.assertFalse(self.panel.enabled)
        self.assertEqual(self.panel.overlay_rows(),[])
        self.assertTrue(hasattr(self.panel,'start_button'))
        self.assertFalse(hasattr(self.panel,'enabled_check'))
        self.assertFalse(hasattr(self.panel,'details_button'))
        self.assertEqual(self.panel.state.text(),'')
        self.assertTrue(self.panel.state.isHidden())
        self.panel.start_button.click();self.feed(2010,1)
        self.assertIsNotNone(self.panel.tracker.run)
        self.assertEqual(self.panel.table.window(),self.panel.window())
        self.assertTrue(self.panel.views.history.isAncestorOf(self.panel.table))
        self.assertEqual(self.panel.notes.window(),self.panel.window())
        self.assertEqual(self.panel.map_input.window(),self.panel.window())
        self.assertFalse(hasattr(self.panel,'options_button'))
        self.assertFalse(hasattr(self.panel,'options_dialog'))

    def train(self):
        self.panel.set_connected(True)
        self.panel.start()
        self.feed(2000)
        for _ in range(31):self.feed(self.panel.tracker.current.exp+10,1)

    def test_live_item_totals_save_with_the_training_segment_and_export(self):
        panel = self.panel
        media = PickupMedia()
        panel.pickup_media = media
        panel.set_connected(True)
        panel.start()
        self.feed(2000)
        for rows in ((), (loot('Bronze Ore', 2),), (loot('Bronze Ore', 2),)):
            self.now += .2
            panel.feed({'atMs': int(self.now * 1000), 'pickupsRead': True, 'pickups': packet(*rows)})
        self.feed(2002, 2)
        self.assertEqual(panel.items_count.text(), '2')
        self.assertEqual(panel.latest_pickup.name.text(), 'Bronze Ore')
        self.assertEqual(panel.latest_pickup.quantity.text(), '×2')
        panel.show();self.app.processEvents()
        panel.items_button.click()
        cell = panel.pickup_details.table.item(0, 0)
        self.assertEqual(cell.text(), 'Bronze Ore')
        self.assertEqual(panel.pickup_details.table.item(0, 2).text(), '2')
        self.app.processEvents()
        self.assertFalse(media.scopes)
        panel.set_pickup_catalog(Catalog.from_items([Item(4010000, 'Bronze Ore'), Item(2000000, 'Bronze Ore')]))
        self.app.processEvents()
        exact_url = source_url(4010000)
        self.assertEqual(media.scopes['training-live-pickups'], (exact_url,))
        self.assertIsNone(cell.data(Qt.ItemDataRole.UserRole))
        image = QImage(16, 16, QImage.Format.Format_ARGB32)
        image.fill(QColor('#ab572d'))
        media.images[exact_url] = image
        media.ready.emit(exact_url)
        self.app.processEvents()
        with patch('price_lens.thumbnails.time.monotonic',return_value=time.monotonic()+1):
            panel.pickup_details.artwork.advance()
        self.assertEqual(cell.icon().pixmap(22, 22).toImage().pixelColor(11, 11), QColor('#ab572d'))
        panel.views.loot_fold.button.click()
        QTest.qWait(210)
        self.assertEqual(media.scopes['training-live-pickups'], ())
        panel.stop()

        panel.history_button.click()
        self.app.processEvents()
        history_cell = panel.table.item(0, 0)
        self.assertIsNotNone(history_cell)
        QTest.mouseClick(panel.table.viewport(), Qt.MouseButton.LeftButton,
                         pos=panel.table.visualItemRect(history_cell).center())
        QTest.qWait(210)
        self.assertTrue(panel.views.details.isVisible())
        self.assertIs(panel.saved_pickup_details.window(),panel)
        self.app.processEvents()
        saved = panel.saved_pickup_details.table.item(0, 0)
        self.assertEqual(saved.text(), 'Bronze Ore')
        self.assertEqual(media.scopes['training-saved-pickups'], (exact_url,))
        self.assertEqual(saved.icon().pixmap(22, 22).toImage().pixelColor(11, 11), QColor('#ab572d'))
        panel.set_pickup_catalog(Catalog.from_items([Item(4010000, 'Bronze Ore'), Item(4010001, 'Bronze Ore')]))
        self.app.processEvents()
        self.assertEqual(media.scopes['training-saved-pickups'], ())
        self.assertIsNone(saved.data(Qt.ItemDataRole.UserRole))
        panel.history_button.click()
        path = Path(self.directory.name) / 'sessions.csv'
        panel.history.export(path)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(row['item_quantity'], '2')
        self.assertEqual(json.loads(row['items_picked_up']), [dict(name='Bronze Ore', category='etc', quantity=2)])

    def test_latest_pickup_requests_art_only_for_the_visible_current_item(self):
        media = PickupMedia()
        card = LatestPickup(media)
        card.resize(260, 50)
        self.addCleanup(card.deleteLater)
        self.addCleanup(card.close)
        ore = Item(4010000, 'Bronze Ore')
        ore_url = source_url(ore.game_id)
        scope = card.IMAGE_SCOPE
        card.present(ItemReceipt(ore.name, 'etc', 2), ore)
        self.assertFalse(media.scopes)
        card.show()
        self.app.processEvents()
        self.assertEqual(media.scopes[scope], (ore_url,))
        image = QImage(16, 16, QImage.Format.Format_ARGB32)
        image.fill(QColor('#ab572d'))
        media.images[ore_url] = image
        media.ready.emit(ore_url)
        self.assertEqual(card.icon.image.pixelColor(12, 12), QColor('#ab572d'))

        unknown = ItemReceipt('A long unresolved item name', 'etc', 3)
        card.present(unknown, None)
        self.assertEqual(media.scopes[scope], ())
        self.assertEqual(card.name.text(), unknown.name)
        self.assertTrue(card.icon.image.isNull())
        media.ready.emit(ore_url)
        self.assertTrue(card.icon.image.isNull())
        card.present(ItemReceipt(ore.name, 'etc', 1), ore)
        card.hide()
        self.assertEqual(media.scopes[scope], ())

    def test_percent_is_default_with_average_recent_and_eta(self):
        self.train()
        self.assertEqual(self.panel.rate.text(),"+360.0%")
        self.assertEqual(self.panel.hour_rate.text(),"+360.0%")
        self.assertEqual(self.panel.elapsed.text(),"00:31")
        self.assertIn("%",self.panel.overlay_rows()[0]["metrics"][1][1])
        self.assertNotIn("EXP",self.panel.overlay_rows()[0]["metrics"][1][1])
        self.assertIn("Lv.",self.panel.overlay_rows()[0]["name"])
        self.assertEqual(self.panel.overlay_rows()[0]["raw_hour"],"+36,000 EXP/hr")

    def test_completing_warmup_keeps_the_same_exp_and_meso_session_running(self):
        self.train();panel=self.panel;run=panel.tracker.run
        self.assertIsNotNone(panel.tracker.window(300)['rate'])
        for _ in range(12):
            self.feed(panel.tracker.current.exp+10,1)
            self.assertTrue(panel.requested);self.assertFalse(panel.user_paused)
            self.assertFalse(panel.recognition_held);self.assertIs(panel.tracker.run,run)
            self.assertFalse(panel.tracker.paused)
        self.assertEqual(panel.history.rows(),[])

    def test_automatic_coverage_hold_and_explicit_reading_pause_have_distinct_messages(self):
        self.train();panel=self.panel;run=panel.tracker.run
        panel.set_connected(False)
        self.assertIn('Waiting for Classic World',panel.state.text())
        self.assertIn('session held',panel.state.text());self.assertTrue(panel.requested)
        panel.set_connected(False,reason='reading-paused')
        self.assertIn('Screen reading paused',panel.state.text())
        self.assertIs(panel.tracker.run,run);self.assertFalse(panel.user_paused)

    def test_same_visible_character_recovers_an_automatic_hold_even_with_unreadable_exp(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        def visual(exp=2000,*,pixels=None,at=None):
            self.now+=1
            raw={**payload(2000 if exp is None else exp),'nameProof':proof() if pixels is None else pixels}
            if exp is None:raw['bar']=None
            panel.feed({'atMs':int((self.now if at is None else at)*1000),'experience':raw})
        # Establish both a real accepted visual identity and a usable pace.
        for second in range(32):visual(2000+second*10)
        run=panel.tracker.run;totals=panel.totals();rate=panel.tracker.window(300)['rate']
        panel.set_connected(False);self.now+=2;panel.set_connected(True)
        visual(None);self.assertTrue(panel.recognition_held)
        visual(None)
        self.assertFalse(panel.recognition_held);self.assertTrue(panel.identity_ready)
        self.assertTrue(panel.requested);self.assertFalse(panel.user_paused)
        self.assertIs(panel.tracker.run,run);self.assertEqual(panel.totals(),totals)
        self.assertEqual(panel.numeric_values()['window']['rate'],rate)
        self.assertEqual(panel.tracker.read_issue,'unreadable')
        # Numbers are still independently required for EXP; the first valid
        # sample reanchors its baseline rather than inventing a hidden gain.
        visual(2600);self.assertEqual(panel.totals(),totals)
        visual(2610);self.assertEqual(panel.totals()['exp'],totals['exp']+10)

    def test_foreign_missing_and_duplicate_name_proofs_cannot_release_an_automatic_hold(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'nameProof':proof()}})
        panel.set_connected(False);self.now+=2;panel.set_connected(True)
        def unreadable(pixels,at):
            panel.feed({'atMs':int(at*1000),'experience':{**payload(),'bar':None,'nameProof':pixels}})
        for pixels in (proof(True),None):
            for _ in range(2):
                self.now+=1;unreadable(pixels,self.now)
                self.assertTrue(panel.recognition_held)
        self.now+=1;unreadable(proof(),self.now);unreadable(proof(),self.now)
        self.assertTrue(panel.recognition_held)
        self.now+=1;unreadable(proof(),self.now)
        self.assertFalse(panel.recognition_held)

    def test_manual_pause_cannot_resume_on_a_different_visible_name_with_unreadable_exp(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'nameProof':proof()}})
        panel.toggle_pause();self.assertTrue(panel.paused_context_ready)
        self.now+=1
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'bar':None,'nameProof':proof(True)}})
        self.assertTrue(panel.user_paused);self.assertFalse(panel.paused_context_ready)
        self.assertFalse(panel.pause_button.isEnabled())
        panel.toggle_pause();self.assertTrue(panel.user_paused)

    def test_tracking_clock_adds_hours_and_keeps_seconds_without_shifting_controls(self):
        from price_lens.experience import clock_text
        self.panel.resize(428,650);self.panel.show();self.panel.set_connected(True);self.panel.start()
        self.app.processEvents();before=self.panel.pause_button.geometry()
        for seconds,expected in ((3599,'59:59'),(3600,'1:00:00'),(3661,'1:01:01'),(36061,'10:01:01')):
            self.panel.elapsed.setText(clock_text(seconds));self.app.processEvents()
            self.assertEqual(self.panel.elapsed.text(),expected)
            self.assertGreaterEqual(self.panel.elapsed.width(),self.panel.elapsed.fontMetrics().horizontalAdvance(expected))
            self.assertEqual(self.panel.pause_button.geometry(),before)

    def test_units_and_rate_labels_remain_consistent_in_each_mode(self):
        self.train()
        self.assertEqual(self.panel.average_caption.text(), 'Average / hr')
        self.assertEqual(self.panel.hour_caption.text(), 'Recent / hr')
        self.assertEqual([w.text() for w in self.panel.meso_captions][1:], ['Average / hr','Recent / hr'])
        self.assertTrue(all('%' in w.text() for w in (self.panel.gain,self.panel.rate,self.panel.hour_rate)))
        self.panel.set_display('raw')
        self.assertTrue(all('EXP' in w.text() for w in (self.panel.gain,self.panel.rate,self.panel.hour_rate)))
        self.panel.set_display('both')
        self.assertTrue(all('%' in w.text() for w in (self.panel.gain,self.panel.rate,self.panel.hour_rate)))
        self.assertEqual([widget.text() for widget in self.panel.raw_figures],
                         ['+310 EXP', '36,000 EXP', '36,000 EXP'])

    def test_meso_units_wait_for_confirmed_log_then_remain_inline(self):
        self.panel.show();self.app.processEvents()
        self.assertEqual(self.panel.meso_heading.text(),'MESO')
        self.assertEqual(self.panel.meso_gain.text(),'—')
        self.panel.set_connected(True);self.panel.start()
        self.pickup();self.pickup(29);self.pickup(29)
        self.now+=2;self.panel.refresh()
        self.assertEqual(self.panel.meso_gain.text(),'+29 mesos')
        self.assertTrue(all(not w.isHidden() for w in self.panel.meso_captions))

    def pickup(self,*amounts):
        from test_meso_tracking import log
        self.now+=.2
        self.panel.feed({'atMs':int(self.now*1000),'pickupsRead':True,'pickups':log(*amounts)})

    def test_warmup_is_explicit_only_during_a_session(self):
        self.assertEqual(self.panel.state.text(), '')
        self.assertTrue(self.panel.state.isHidden())
        self.panel.set_connected(True);self.panel.start();self.feed(2000)
        self.assertIn('Measuring pace', self.panel.state.text())
        self.assertIn('30s', self.panel.state.text())
        for _ in range(31):self.feed(self.panel.tracker.current.exp+10,1)
        self.assertNotIn('remaining', self.panel.state.toolTip())
        self.panel.stop()
        self.assertTrue(self.panel.state.isHidden())

    def test_exp_and_meso_rate_columns_align_at_compact_and_wide_sizes(self):
        self.train();self.panel.show()
        for width in (428,608):
            self.panel.resize(width,650);self.app.processEvents()
            for exp,money in ((self.panel.gain,self.panel.meso_gain),
                              (self.panel.rate,self.panel.meso_rate),(self.panel.hour_rate,self.panel.meso_hour)):
                self.assertEqual(exp.mapTo(self.panel,exp.rect().topLeft()).x(),money.mapTo(self.panel,money.rect().topLeft()).x())
                self.assertEqual(exp.width(),money.width())

    def test_raw_and_both_keep_percentage_first(self):
        self.train()
        self.panel.set_display("raw")
        self.assertEqual(self.panel.rate.text(),"36,000 EXP")
        self.assertEqual(self.panel.hour_rate.text(),"36,000 EXP")
        self.assertEqual(self.panel.overlay_rows()[0]["metrics"][1][1],"600 EXP")
        self.assertNotIn("raw_hour",self.panel.overlay_rows()[0])
        self.panel.set_display("both")
        self.assertIn("%",self.panel.rate.text())
        self.assertIn("%",self.panel.overlay_rows()[0]["metrics"][1][1])
        self.assertEqual(self.panel.overlay_rows()[0]["raw_gain"],"+310 EXP")
        self.assertEqual(self.panel.overlay_rows()[0]["raw_hour"],"+36,000 EXP/hr")

    def test_pause_excludes_unseen_gain_and_stop_saves_without_restarting(self):
        self.train()
        self.panel.pause_button.click()
        self.assertTrue(self.panel.tracker.paused)
        self.assertEqual(self.panel.pause_button.text(),"Resume tracking")
        before=self.panel.tracker.run.exp
        self.feed(3000,1)
        self.assertEqual(self.panel.tracker.run.exp,before)
        self.panel.save_button.click()
        self.assertEqual(len(self.panel.history.rows()),1)
        self.assertIsNone(self.panel.tracker.run)
        self.assertFalse(self.panel.enabled)
        self.assertEqual(self.panel.overlay_rows(),[])
        self.assertFalse(self.panel.user_paused)

    def test_global_context_loss_does_not_count_hidden_gain(self):
        self.panel.set_connected(True);self.panel.start();self.feed(2000);self.feed(2010,1)
        self.panel.set_connected(False);self.panel.set_connected(True)
        self.feed(2500,1);self.assertTrue(self.panel.recognition_held)
        self.feed(2510,1);self.assertFalse(self.panel.recognition_held)
        self.feed(2520,1)
        self.assertEqual(self.panel.tracker.run.exp,20)

    def test_recognition_hold_preserves_session_and_pace_while_another_character_is_visible(self):
        self.train();self.pickup();self.pickup(600);self.pickup(600)
        panel=self.panel;run=panel.tracker.run
        panel.tracker.map_name=run.map_name='Original map'
        self.now+=2;panel.refresh()
        panel.set_connected(True,frame_at=self.now)
        totals=panel.totals();seconds=panel.mesos.seconds;money=panel.mesos.gain
        current=panel.tracker.current;events=list(panel.tracker.events);recent=list(panel.mesos.recent)
        pace=(panel.rate.text(),panel.hour_rate.text(),panel.eta.text(),panel.meso_rate.text())
        epoch=panel.tracking_epoch
        panel.set_connected(False,frame_at=0)
        self.assertGreater(panel.tracking_epoch,epoch)
        self.now+=60
        panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                    'experience':payload(5000),'pickupsRead':True,'pickups':{'valid':True,'lines':[]}})
        panel.set_connected(True,frame_at=self.now)
        for _ in range(3):
            self.now+=1;panel.set_connected(True,frame_at=self.now)
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'experience':{**payload(5000,name='OtherCharacter'),'mapRead':True,'map':{'map':'Other map'}}})
        self.assertTrue(panel.recognition_held);self.assertFalse(panel.user_paused)
        self.assertIs(panel.tracker.run,run);self.assertEqual(panel.tracker.current,current)
        self.assertEqual(panel.tracker.map_name,'Original map');self.assertEqual(panel.totals(),totals)
        self.assertEqual(panel.mesos.seconds,seconds);self.assertEqual(panel.mesos.gain,money)
        self.assertEqual(list(panel.tracker.events),events);self.assertEqual(list(panel.mesos.recent),recent)
        self.assertEqual((panel.rate.text(),panel.hour_rate.text(),panel.eta.text(),panel.meso_rate.text()),pace)
        self.assertEqual(panel.mesos.last_pickup,600);self.assertEqual(panel.history.rows(),[])
        self.assertEqual(panel.overlay_rows(),[])
        self.now+=1;panel.set_connected(True,frame_at=self.now);self.feed(current.exp+100)
        self.assertTrue(panel.recognition_held)
        self.now+=1;panel.set_connected(True,frame_at=self.now);self.feed(current.exp+110)
        self.assertFalse(panel.recognition_held);self.assertIs(panel.tracker.run,run)
        self.assertEqual(panel.totals(),totals);self.assertEqual(panel.mesos.seconds,seconds)
        panel.set_connected(True);self.feed(current.exp+120,1)
        self.assertEqual(panel.totals()['exp'],totals['exp']+10)
        self.pickup(900);self.pickup(900,50);self.pickup(900,50)
        self.assertEqual(panel.mesos.gain,money+50)

    def test_verified_frame_clock_never_counts_delivery_delay_or_dead_capture(self):
        panel=self.panel;panel.set_connected(True,frame_at=self.now);panel.start();self.feed(2000)
        started=self.now
        self.now+=1;panel.set_connected(True,frame_at=started+1)
        self.assertAlmostEqual(panel.mesos.seconds,1)
        self.now+=.7;panel.refresh()
        self.assertAlmostEqual(panel.mesos.seconds,1)
        self.now+=1;panel.set_connected(False,frame_at=0)
        self.now+=90;panel.refresh()
        self.assertAlmostEqual(panel.mesos.seconds,1)
        panel.set_connected(True,frame_at=self.now)
        self.feed(2500,1);panel.set_connected(True,frame_at=self.now)
        self.feed(2510,1);panel.set_connected(True,frame_at=self.now)
        self.assertFalse(panel.recognition_held)
        self.assertAlmostEqual(panel.mesos.seconds,2)

    def test_epoch_and_source_timestamp_reject_pending_results_across_transitions(self):
        panel=self.panel;panel.set_connected(True);panel.start();self.feed(2000);self.feed(2010,1)
        old_epoch=panel.tracking_epoch;old_at=int(self.now*1000);old_exp=panel.tracker.current.exp
        panel.toggle_pause();self.now+=1;panel.toggle_pause()
        self.assertEqual(panel.tracking_epoch,old_epoch+2)
        for epoch,at in ((old_epoch,int(self.now*1000)),(panel.tracking_epoch,old_at),(True,int(self.now*1000))):
            panel.feed({'atMs':at,'trackingEpoch':epoch,'experience':payload(4000)})
            self.assertEqual(panel.tracker.current.exp,old_exp)
        self.feed(2500,1);self.feed(2510,1)
        self.assertEqual(panel.tracker.run.exp,20)
        epoch=panel.tracking_epoch;panel.stop();self.assertEqual(panel.tracking_epoch,epoch+1)
        panel.start();self.assertEqual(panel.tracking_epoch,epoch+2)
        panel.feed({'atMs':int(self.now*1000),'trackingEpoch':epoch,'experience':payload(5000)})
        self.assertIsNone(panel.tracker.run)

    def test_returning_same_visual_identity_can_rebaseline_several_hidden_levels(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        def named(exp,level=27,total=10000):
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'experience':{**payload(exp,total,level),'nameProof':proof()}})
        named(2000)
        for _ in range(31):self.now+=1;named(panel.tracker.current.exp+10)
        run=panel.tracker.run;totals=panel.totals();events=list(panel.tracker.events)
        panel.set_connected(False);self.now+=60;panel.set_connected(True)
        self.now+=1;named(4000,30,20000)
        self.assertTrue(panel.recognition_held);self.assertEqual(panel.tracker.current.level,27)
        self.now+=1;named(4010,30,20000)
        self.assertFalse(panel.recognition_held);self.assertIs(panel.tracker.run,run)
        self.assertEqual(panel.tracker.current.level,30);self.assertEqual(panel.totals(),totals)
        self.assertEqual(list(panel.tracker.events),events);self.assertEqual(panel.history.rows(),[])
        self.now+=1;named(4020,30,20000)
        self.assertEqual(panel.totals()['exp'],totals['exp']+10)

    def test_held_identity_requires_two_consistent_levels_and_never_counts_duplicate_frames(self):
        panel=self.panel;panel.set_connected(True);panel.start();self.feed(2000)
        panel.set_connected(False);self.now+=1;panel.set_connected(True)
        self.feed(2500)
        self.feed(2500);self.assertTrue(panel.recognition_held)
        self.now+=1
        panel.feed({'atMs':int(self.now*1000),'experience':payload(3000,20000,30)})
        self.assertTrue(panel.recognition_held)
        self.now+=1
        panel.feed({'atMs':int(self.now*1000),'experience':payload(3010,20000,30)})
        self.assertFalse(panel.recognition_held);self.assertEqual(panel.tracker.current.level,30)
        self.assertEqual(panel.tracker.run.exp,0)

    def test_bad_exp_digits_keep_verified_pickup_tracking_active(self):
        panel=self.panel;panel.set_connected(True);panel.start();self.feed(2000)
        epoch=panel.tracking_epoch
        self.now+=1;panel.feed({'atMs':int(self.now*1000),'experience':{}})
        self.pickup();self.pickup(600);self.pickup(600)
        self.assertEqual(panel.mesos.gain,600);self.assertFalse(panel.recognition_held)
        self.assertEqual(panel.tracking_epoch,epoch)

    def test_meso_only_tracking_reseeds_after_recognition_returns_without_waiting_for_exp(self):
        panel=self.panel;panel.set_connected(True);panel.start()
        self.pickup();self.pickup(600);self.pickup(600)
        panel.set_connected(False);self.now+=10;panel.set_connected(True)
        self.assertFalse(panel.recognition_held)
        self.pickup(900);self.pickup(900,50);self.pickup(900,50)
        self.assertEqual(panel.mesos.gain,650);self.assertIsNone(panel.tracker.current)

    def test_pickup_frame_identity_proof_cannot_switch_or_retrain_the_captured_character(self):
        from test_tracking_identity import proof
        from test_meso_tracking import log
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'nameProof':proof()}})
        reference=panel.identity.reference;run=panel.tracker.run
        for rows in ((),(600,),(600,)):
            self.now+=.2
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'pickupsRead':True,'pickupNameProof':proof(),'pickups':log(*rows)})
        self.assertEqual(panel.mesos.gain,600)
        epoch=panel.tracking_epoch;self.now+=.2
        panel.feed({'atMs':int(self.now*1000),'trackingEpoch':epoch,'pickupsRead':True,
                    'pickupNameProof':proof(True),'pickups':log(600,5000)})
        self.assertTrue(panel.recognition_held);self.assertGreater(panel.tracking_epoch,epoch)
        self.assertEqual(panel.mesos.gain,600);self.assertIs(panel.tracker.run,run)
        self.assertIs(panel.identity.reference,reference);self.assertIsNone(panel.mesos.lines)
        for _ in range(2):
            self.now+=1
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'experience':{**payload(2500),'nameProof':proof()}})
        self.assertFalse(panel.recognition_held);self.assertEqual(panel.mesos.gain,600)

    def test_missing_pickup_name_proof_holds_only_the_job_and_retains_continuity(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'nameProof':proof()}})
        epoch=panel.tracking_epoch;reference=panel.identity.reference
        self.pickup();self.pickup(29)
        self.now+=.2
        panel.feed({'atMs':int(self.now*1000),'pickupsRead':True,'pickupNameProof':None,
                    'pickups':{'valid':True,'lines':[]}})
        self.assertFalse(panel.recognition_held);self.assertEqual(panel.tracking_epoch,epoch)
        self.assertIs(panel.identity.reference,reference)
        self.assertEqual(panel.pickup_issue,'checking_name')
        self.pickup(29)
        self.assertEqual(panel.mesos.gain,29)
        self.assertEqual(panel.metrics.counts['pickup.name_missing'],1)

    def test_pickups_continue_during_exp_numeric_confirmation_for_verified_character(self):
        from test_tracking_identity import proof
        from test_meso_tracking import log
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(),'nameProof':proof()}})
        self.now+=.2
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(100,20000,30),'nameProof':proof()}})
        self.assertIsNotNone(panel.tracker.candidate)
        current=panel.tracker.current;epoch=panel.tracking_epoch
        for rows in ((),(50,),(50,),(50,50),(50,50)):
            self.now+=.2
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':epoch,'pickupsRead':True,
                        'pickupNameProof':proof(),'pickups':log(*rows)})
        self.assertEqual(panel.mesos.gain,100)
        self.assertIs(panel.tracker.current,current)
        self.assertIsNotNone(panel.tracker.candidate)
        self.assertFalse(panel.recognition_held)
        self.assertEqual(panel.metrics.counts['pickup.accepted'],5)

    def test_pickup_waiting_distinguishes_real_cover_from_delayed_reading(self):
        panel=self.panel;panel.set_connected(True);panel.start()
        for issue,text in (('late_frame','delayed'),('unreadable','Reading pickup')):
            panel.set_pickup_issue(issue)
            self.assertIn(text,panel.state.text())
            self.assertEqual(panel.overlay_rows()[1]['compact_note'],'')
        panel.set_pickup_issue('covered')
        self.assertIn('covered',panel.state.text())
        self.assertEqual(panel.overlay_rows()[1]['compact_note'],'')
        self.now+=.6;panel.set_pickup_issue('covered')
        self.assertEqual(panel.overlay_rows()[1]['compact_note'],'')
        self.now+=.5
        self.assertEqual(panel.overlay_rows()[1]['compact_note'],'Log covered')
        self.pickup()
        self.assertEqual(panel.pickup_issue,'')
        self.assertNotIn('covered',panel.state.text())
        self.assertEqual(panel.overlay_rows()[1]['compact_note'],'')

    def test_stop_then_start_on_another_character_discards_only_the_old_session_binding(self):
        from test_tracking_identity import proof
        from test_meso_tracking import log
        panel=self.panel;panel.set_connected(True);panel.start()
        def exp(name,amount,alternate):
            self.now+=.2
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'experience':{**payload(amount,name=name),'nameProof':proof(alternate)}})
        exp('Fixture A',2000,False);exp('Fixture A',2010,False)
        old_run=panel.tracker.run;old_key=panel.identity.reference.key;old_epoch=panel.tracking_epoch
        panel.stop();saved=panel.history.rows()
        self.assertEqual(len(saved),1);self.assertEqual(saved[0]['character'],'Fixture A')
        self.now+=.2;panel.start()
        epoch=panel.tracking_epoch
        # A fresh job from B can finish before its first EXP result. It must
        # not require reconfirming A after the user explicitly ended A's run.
        self.now+=.2
        panel.feed({'atMs':int(self.now*1000),'trackingEpoch':epoch,'pickupsRead':True,
                    'pickupNameProof':proof(True),'pickups':log()})
        self.assertFalse(panel.recognition_held)
        self.assertEqual(panel.tracking_epoch,epoch)
        self.assertIsNone(panel.tracker.current)
        self.assertIsNone(panel.identity.reference)
        self.assertTrue(panel.mesos.observed)
        panel.feed({'atMs':int(self.now*1000),'trackingEpoch':old_epoch,'pickupsRead':True,
                    'pickupNameProof':proof(),'pickups':log(9999)})
        self.assertEqual(panel.mesos.gain,0)
        exp('Fixture B',2000,True);exp('Fixture B',2010,True)
        for _ in range(2):
            self.now+=.2
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'pickupsRead':True,'pickupNameProof':proof(True),'pickups':log(29)})
        self.assertFalse(panel.recognition_held)
        self.assertIsNot(panel.tracker.run,old_run)
        self.assertEqual(panel.tracker.current.character,'Fixture B')
        self.assertNotEqual(panel.identity.reference.key,old_key)
        self.assertEqual(panel.tracker.run.exp,10)
        self.assertEqual(panel.mesos.gain,29)
        self.assertEqual(panel.history.rows(),saved)

    def test_fresh_start_keeps_an_unsaved_completed_run_while_clearing_old_identity(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        for exp in (2000,2010):
            self.now+=.2
            panel.feed({'atMs':int(self.now*1000),'trackingEpoch':panel.tracking_epoch,
                        'experience':{**payload(exp,name='Fixture A'),'nameProof':proof()}})
        finished=panel.tracker.run
        with patch.object(panel.history,'save',side_effect=OSError('Fixture history unavailable')):
            panel.stop()
            self.assertEqual(panel.tracker.completed,[finished])
            self.now+=.2;panel.start()
            self.assertEqual(panel.tracker.completed,[finished])
            self.assertIsNone(panel.tracker.current)
            self.assertIsNone(panel.identity.reference)
        panel.persist_completed()
        self.assertEqual(panel.tracker.completed,[])
        self.assertEqual(len(panel.history.rows()),1)
        self.assertEqual(panel.history.rows()[0]['character'],'Fixture A')
        self.assertEqual(panel.history.rows()[0]['exp'],10)

    def test_stop_while_paused_then_fresh_start_clears_pause_but_preserves_manual_fields(self):
        panel=self.panel;panel.set_connected(True);panel.start()
        panel.map_input.setText('Manual route');panel.notes.setText('Manual notes')
        panel.tracker.map_name='Previously detected map'
        panel.toggle_pause();self.assertTrue(panel.tracker.paused)
        panel.stop();self.now+=.2;panel.start()
        self.assertFalse(panel.user_paused);self.assertFalse(panel.tracker.paused)
        self.assertFalse(panel.recognition_held)
        self.assertIsNone(panel.tracker.current);self.assertIsNone(panel.identity.reference)
        self.assertEqual(panel.tracker.map_name,'')
        self.assertEqual((panel.map_input.text(),panel.notes.text()),('Manual route','Manual notes'))
        self.feed(2000,.2);self.feed(2010,.2)
        self.assertEqual(panel.tracker.run.exp,10)
        self.assertEqual((panel.tracker.run.map_name,panel.tracker.run.notes),('Manual route','Manual notes'))

    def test_paused_session_survives_another_character_and_map_without_resetting(self):
        self.train();self.pickup();self.pickup(1200);self.pickup(1200)
        panel=self.panel;run=panel.tracker.run;panel.tracker.map_name=run.map_name='Original map'
        panel.toggle_pause();totals=panel.totals();money=panel.mesos.gain;seconds=panel.mesos.seconds
        panel.set_connected(False);panel.set_connected(True)
        for _ in range(3):
            self.now+=1
            panel.feed({'atMs':int(self.now*1000),'experience':{**payload(5000,name='OtherCharacter'),
                        'mapRead':True,'map':{'map':'Other map'}},'pickupsRead':True,'pickups':{'valid':True,'lines':[]}})
        self.assertIs(panel.tracker.run,run);self.assertEqual(panel.tracker.current.character,'TestWarrior')
        self.assertEqual(panel.tracker.map_name,'Original map');self.assertEqual(panel.totals(),totals)
        self.assertEqual(panel.mesos.gain,money);self.assertEqual(panel.mesos.seconds,seconds)
        self.assertTrue(panel.user_paused);self.assertTrue(panel.tracker.paused);self.assertTrue(panel.mesos.paused)
        self.assertFalse(panel.pause_button.isEnabled());self.assertEqual(panel.overlay_rows(),[])
        self.assertIn('TestWarrior',panel.state.text());self.assertEqual(panel.history.rows(),[])
        panel.toggle_pause();self.assertTrue(panel.user_paused)
        exp=panel.tracker.current.exp
        self.feed(exp+500,1);self.assertEqual(panel.overlay_rows(),[])
        self.feed(exp+500,1)
        self.assertTrue(panel.pause_button.isEnabled());self.assertEqual(len(panel.overlay_rows()),2)
        self.assertEqual(panel.totals(),totals);self.assertIs(panel.tracker.run,run)
        panel.toggle_pause();self.feed(exp+500,1);self.feed(exp+510,1)
        self.assertEqual(panel.totals()['exp'],totals['exp']+10)
        self.pickup(5000);self.pickup(5000,100);self.pickup(5000,100)
        self.assertEqual(panel.mesos.gain,money+100)

    def test_stopped_reader_ignores_gain_and_new_session_starts_clean(self):
        self.panel.set_connected(True);self.panel.start();self.feed(2000);self.feed(2010,1)
        self.panel.stop();self.feed(3000,1)
        self.assertFalse(self.panel.enabled);self.assertIsNone(self.panel.tracker.run)
        self.now+=6;self.panel.start();self.feed(3010,1);self.feed(3020,1)
        self.assertEqual(self.panel.tracker.run.exp,10)

    def test_stale_readings_hold_the_overlay_and_watch_timer(self):
        self.train();before=self.panel.tracker.run.seconds
        self.now+=6;self.panel.refresh()
        self.assertIn("Reading held",self.panel.overlay_rows()[0]["status"])
        self.assertEqual(self.panel.tracker.run.seconds,before)
        self.assertIn("Reading held",self.panel.state.text())

    def test_inconsistent_exp_is_explained_separately_from_an_unreadable_bar(self):
        self.train();self.now+=6
        self.panel.feed({'atMs':int(self.now*1000),'experience':payload(4000,12_000)})
        self.assertIn('Checking EXP values',self.panel.state.text())
        self.assertEqual(self.panel.overlay_rows()[0]['compact_note'],'Checking EXP')
        self.assertNotIn('unreadable',self.panel.state.text())
        self.now+=1;self.panel.feed({'atMs':int(self.now*1000),'experience':{}})
        self.assertIn('Reading held',self.panel.state.text())

    def test_warmup_counts_clear_reading_time_and_gain_can_appear_before_rates(self):
        self.panel.set_connected(True);self.panel.start();self.feed(2000);self.feed(2010,2)
        self.assertEqual(self.panel.overlay_rows()[0]['text'],'+0.10%')
        self.assertEqual(self.panel.overlay_rows()[0]['raw_hour'],'— EXP/hr')
        self.assertIsNone(self.panel.tracker.window(300)['rate'])
        self.assertIn('clear EXP readings remaining',self.panel.state.toolTip())
        self.now+=60;self.feed(2500)
        self.assertIsNone(self.panel.tracker.window(300)['rate'])
        self.assertIn('clear EXP readings remaining',self.panel.state.toolTip())
        self.assertEqual(self.panel.overlay_rows()[0]['text'],'+0.10%')
        for _ in range(31):self.feed(self.panel.tracker.current.exp+10,1)
        self.assertIsNotNone(self.panel.tracker.window(300)['rate'])

    def test_shared_rate_explanation_replaces_normal_overlay_window_labels(self):
        self.panel.set_connected(True);self.panel.start();self.feed(2000)
        self.assertIn('Measuring pace',self.panel.overlay_rows()[0]['status'])
        self.assertEqual(self.panel.overlay_rows()[0]['basis'],'')
        for _ in range(361):self.feed(self.panel.tracker.current.exp+1,1)
        row=self.panel.overlay_rows()[0]
        self.assertEqual(row['basis'],'')
        self.assertEqual(row['status'],'')
        self.assertEqual(self.panel.state.text(),'')
        self.assertEqual(self.panel.hour_caption.toolTip(),'Rates based on the last 5 minutes')
        self.assertAlmostEqual(self.panel.tracker.window(300)['seconds'],300)
        self.assertGreater(self.panel.mesos.seconds,300)
        self.assertTrue(row['footer'].startswith('ETA '))
        self.panel.toggle_pause()
        self.assertEqual(self.panel.overlay_rows()[0]['compact_note'],'Paused')
        self.assertEqual(self.panel.overlay_rows()[0]['basis'],'')

    def test_raw_overlay_keeps_units_consistent_while_raw_rate_is_unavailable(self):
        self.train()
        self.panel.set_display('raw')
        values=self.panel.numeric_values()
        values['window'].update(rate=.05,exp_hour=None)
        fields=dict(self.panel.overlay_rows()[0]['metrics'])
        self.assertEqual(fields['Per minute'],'—')
        self.assertEqual(fields['Per hour'],'—')

    def test_shared_pickup_tracking_holds_pause_and_saves_its_basis(self):
        self.train();self.pickup();self.pickup(1200);self.pickup(1200)
        self.now+=2;self.panel.refresh()
        self.assertEqual(self.panel.meso_gain.text(),'+1,200 mesos')
        self.assertEqual(self.panel.overlay_rows()[1]['text'],'+1,200')
        self.assertNotIn('meso',self.panel.overlay_rows()[0]['footer'].lower())
        self.panel.toggle_pause();self.pickup(5000);self.pickup(5000)
        self.assertEqual(self.panel.mesos.gain,1200)
        self.panel.toggle_pause();self.pickup(5000);self.pickup(5000,100);self.pickup(5000,100)
        self.panel.stop();saved=self.panel.history.rows()[0]
        self.assertEqual(saved['mesos'],1300);self.assertEqual(saved['meso_basis'],'pickups')
        self.assertIsNone(saved['wallet_end'])

    def test_pickups_can_be_saved_without_readable_exp(self):
        self.panel.set_connected(True);self.panel.start()
        self.pickup();self.pickup(1200);self.pickup(1200)
        self.assertEqual(self.panel.mesos.gain,1200)
        self.assertEqual(len(self.panel.overlay_rows()),2)
        self.panel.stop();self.assertEqual(self.panel.history.rows()[0]['mesos'],1200)

    def test_overlay_numbers_are_throttled_but_pause_updates_immediately(self):
        self.train();self.now+=1;self.panel.refresh()
        self.panel.mesos.observed=True;self.panel.mesos.gain=100;self.panel.refresh()
        first=self.panel.overlay_rows();gain=self.panel.gain.text();clock=self.panel.elapsed.text()
        self.panel.mesos.gain=200
        self.feed(self.panel.tracker.current.exp+10,1)
        updated=self.panel.overlay_rows()
        self.assertEqual([{k:v for k,v in row.items() if k!='clock'} for row in updated],
                         [{k:v for k,v in row.items() if k!='clock'} for row in first])
        self.assertEqual(self.panel.gain.text(),gain);self.assertNotEqual(self.panel.elapsed.text(),clock)
        self.assertEqual(self.panel.meso_gain.text(),'+100 mesos')
        self.feed(self.panel.tracker.current.exp+10,1)
        self.assertNotEqual(self.panel.overlay_rows(),first)
        self.assertEqual(self.panel.gain.text(),self.panel.overlay_rows()[0]['text'])
        self.assertEqual(self.panel.meso_gain.text(),'+200 mesos');self.assertEqual(self.panel.overlay_rows()[1]['text'],'+200')
        self.panel.toggle_pause();self.assertEqual(self.panel.overlay_rows()[0]['status'],'Paused')

    def test_pause_freezes_the_last_displayed_eta_and_rates_through_long_delays(self):
        self.train();eta=self.panel.eta.text();rates=(self.panel.rate.text(),self.panel.hour_rate.text())
        footer=self.panel.overlay_rows()[0]['footer'];self.panel.toggle_pause()
        for seconds in (1,6,60,600):
            self.now+=seconds;self.feed(4000)
            self.assertEqual(self.panel.eta.text(),eta)
            self.assertEqual((self.panel.rate.text(),self.panel.hour_rate.text()),rates)
            self.assertEqual(self.panel.overlay_rows()[0]['footer'],footer)
        self.assertEqual(self.panel.eta_caption.text(),'Level 28 · ETA')
        self.assertEqual(footer,f'ETA {eta}')

    def test_detected_map_header_keeps_the_start_of_the_name_and_full_tooltip(self):
        self.panel.set_connected(True);self.panel.start();self.feed(2000)
        full='Victoria Road: Tree Dungeon, Forest Up North V'
        self.panel.tracker.map_name=full;self.panel.resize(428,650);self.panel.show();self.panel.refresh();self.app.processEvents()
        self.assertEqual(self.panel.map_input.placeholderText(),'Tree Dungeon, Forest Up North V')
        self.assertEqual(self.panel.map_input.toolTip(),full)
        self.assertEqual(self.panel.map_input.text(),'')
        self.assertEqual(self.panel.tracker.map_name,full)
        self.assertGreaterEqual(self.panel.map_input.width(),self.panel.map_input.fontMetrics().horizontalAdvance(self.panel.map_input.placeholderText()))
        self.panel.map_input.setText('My map: route 1');self.panel.refresh()
        self.assertEqual(self.panel.map_input.text(),'My map: route 1')

    def test_map_changes_save_a_segment_and_continue_the_total_timer(self):
        self.train()
        before=self.panel.totals()["seconds"]
        self.panel.tracker.map_name="Old map"
        for _ in range(2):
            self.now+=1
            self.panel.feed({"atMs":int(self.now*1000),"experience":{**payload(self.panel.tracker.current.exp+10),"mapRead":True,"map":{"map":"New map"}}})
        self.assertIsNotNone(self.panel.tracker.run)
        self.assertEqual(self.panel.tracker.run.map_name,"New map")
        self.assertGreaterEqual(self.panel.totals()["seconds"],before)
        self.assertEqual(len(self.panel.history.rows()),1)

    def test_map_changes_retain_rates_gains_pickups_and_warmup_progress(self):
        self.train();self.pickup();self.pickup(120);self.pickup(120)
        run=self.panel.tracker.run;self.panel.tracker.map_name=run.map_name='Old map'
        gains=self.panel.totals();money=self.panel.mesos.gain;seconds=self.panel.mesos.seconds
        for _ in range(2):
            self.now+=1
            self.panel.feed({'atMs':int(self.now*1000),'experience':{**payload(self.panel.tracker.current.exp),'mapRead':True,'map':{'map':'New map'}}})
        self.assertIsNot(self.panel.tracker.run,run)
        self.assertIsNotNone(self.panel.tracker.window(300)['rate'])
        self.assertAlmostEqual(self.panel.totals()['exp'],gains['exp'])
        self.assertEqual(self.panel.mesos.gain,money);self.assertGreater(self.panel.mesos.seconds,seconds)
        self.assertEqual(self.panel.mesos.last_pickup,120)
        self.assertNotIn('remaining',self.panel.state.toolTip())

    def test_resume_reacquires_without_restarting_exp_or_meso_pace(self):
        self.train();self.pickup();self.pickup(120);self.pickup(120)
        self.now+=2;self.panel.refresh();before=self.panel.overlay_rows();rates=(self.panel.rate.text(),self.panel.meso_rate.text())
        seconds=self.panel.tracker.window(300)['seconds']
        self.panel.toggle_pause();self.now+=90;self.panel.refresh();clock=self.panel.elapsed.text()
        self.panel.toggle_pause();self.assertTrue(self.panel.reacquiring)
        self.assertEqual((self.panel.rate.text(),self.panel.meso_rate.text()),rates)
        self.assertEqual(self.panel.overlay_rows()[0]['compact_note'],'Reacquiring')
        self.feed(self.panel.tracker.current.exp+100,1)
        self.assertFalse(self.panel.reacquiring)
        self.assertIsNotNone(self.panel.tracker.window(300)['rate'])
        self.assertEqual(self.panel.tracker.window(300)['seconds'],seconds)
        self.assertNotIn('remaining',self.panel.state.toolTip());self.assertNotEqual(self.panel.elapsed.text(),clock)
        self.assertEqual(self.panel.overlay_rows()[0]['metrics'],before[0]['metrics'])

    def test_meso_footer_has_last_pickup_and_paused_header_survives_empty_basis(self):
        self.train();self.pickup();self.pickup(29);self.pickup(29);self.now+=2;self.panel.refresh()
        meso=self.panel.overlay_rows()[1]
        self.assertEqual(meso['basis'],'');self.assertEqual(meso['footer'],'Last pickup: +29')
        self.assertTrue(all(value.startswith('+') for _,value in meso['metrics']))
        self.panel.toggle_pause();meso=self.panel.overlay_rows()[1]
        self.assertEqual(meso['compact_note'],'Paused');self.assertEqual(meso['footer'],'Last pickup: +29')

    def test_same_name_pixels_with_z_two_ocr_flips_do_not_split_a_session(self):
        from test_tracking_identity import proof
        self.panel.set_connected(True);self.panel.start()
        for index,name in enumerate(('achZ','ach2','achZ','ach2','ach2')):
            self.now+=1
            self.panel.feed({'atMs':int(self.now*1000),'experience':{**payload(2000+index*10,name=name),'nameProof':proof()}})
        self.assertEqual(self.panel.tracker.current.character,'achZ')
        self.assertEqual(self.panel.tracker.run.exp,40);self.assertEqual(self.panel.history.rows(),[])
        run=self.panel.tracker.run;self.panel.toggle_pause();self.panel.interrupt_context()
        for _ in range(2):
            self.now+=1;self.panel.feed({'atMs':int(self.now*1000),'experience':{**payload(2100,name='ach2'),'nameProof':proof()}})
        self.assertTrue(self.panel.paused_context_ready);self.assertIs(self.panel.tracker.run,run)

    def test_first_ocr_spelling_refines_without_losing_pace_gains_or_history_grouping(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        def named(exp,name):
            self.now+=1;panel.feed({'atMs':int(self.now*1000),
                'experience':{**payload(exp,name=name),'nameProof':proof()}})
        named(2000,'ach2')
        for n in range(1,32):named(2000+n*10,'ach2')
        self.pickup();self.pickup(120);self.pickup(120)
        run=panel.tracker.run;key=panel.tracker.current.identity_key;epoch=panel.watch_epoch
        gained=run.exp;seconds=run.seconds;money=panel.mesos.gain
        panel.history.save(run);panel.refresh_history()
        panel.filter.setCurrentIndex(panel.filter.findData('ach2'))
        for n in range(1,8):named(2310+n*10,'achZ')
        self.assertIs(panel.tracker.run,run);self.assertEqual(run.character,'achZ')
        self.assertEqual(panel.tracker.current.character,'achZ');self.assertEqual(panel.character.text(),'achZ')
        self.assertEqual(panel.tracker.current.identity_key,key);self.assertEqual(run.identity_key,key)
        self.assertEqual(run.exp,gained+70);self.assertGreater(run.seconds,seconds)
        self.assertIsNotNone(panel.tracker.window(300)['rate']);self.assertGreater(panel.tracker.window(300)['seconds'],30)
        self.assertEqual(panel.watch_epoch,epoch);self.assertEqual(panel.mesos.gain,money)
        self.assertEqual(len(panel.history.rows()),1);self.assertEqual(panel.history.rows()[0]['character'],'achZ')
        self.assertEqual(panel.table.rowCount(),1)
        named(2390,'ach2');self.assertEqual(run.character,'achZ')
        self.assertEqual(panel.history.rows()[0]['character'],'achZ')

    def test_rejected_stale_missing_proof_and_cached_reads_do_not_refine_spelling(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start();self.now+=1
        at=int(self.now*1000)
        panel.feed({'atMs':at,'experience':{**payload(name='ach2'),'nameProof':proof()}})
        for _ in range(10):
            panel.feed({'atMs':at,'experience':{**payload(2010,name='achZ'),'nameProof':proof()}})
        for cached,with_proof,bar in ((False,True,None),(False,False,payload()['bar']),(True,True,payload()['bar'])):
            for _ in range(8):
                self.now+=1;value={**payload(name='achZ'),'bar':bar,'cached':cached}
                if with_proof:value['nameProof']=proof()
                panel.feed({'atMs':int(self.now*1000),'experience':value})
        self.assertEqual(panel.identity.reference.name,'ach2')
        self.assertEqual(panel.tracker.current.character,'ach2')
        self.assertEqual(len(panel.identity.reference.observations),1)

    def test_display_refinement_does_not_restart_the_two_second_numeric_snapshot(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        def named(exp,name):panel.feed({'atMs':int(self.now*1000),
            'experience':{**payload(exp,name=name),'nameProof':proof()}})
        named(2000,'ach2')
        for n in range(1,6):self.now+=1;named(2000+10*n,'achZ')
        self.now+=.5;panel.numeric_snapshot=None;panel.refresh()
        snapshot=panel.numeric_snapshot;stamp=panel.numeric_at
        values=(snapshot['reading'].exp,dict(snapshot['window']),dict(snapshot['totals']))
        self.now+=.5;named(2060,'achZ')
        self.assertEqual(panel.tracker.current.character,'achZ');self.assertEqual(panel.character.text(),'achZ')
        self.assertIs(panel.numeric_snapshot,snapshot);self.assertEqual(panel.numeric_at,stamp)
        self.assertEqual((snapshot['reading'].exp,snapshot['window'],snapshot['totals']),values)
        self.assertEqual(snapshot['reading'].character,'achZ')

    def test_paused_visual_a_b_a_reconfirmation_never_trains_display_spelling(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start();self.now+=1
        panel.feed({'atMs':int(self.now*1000),'experience':{**payload(name='ach2'),'nameProof':proof()}})
        run=panel.tracker.run;key=panel.tracker.current.identity_key
        panel.toggle_pause();panel.interrupt_context()
        for other in (True,True,False,False,False,False,False,False,False,False):
            self.now+=1;panel.feed({'atMs':int(self.now*1000),
                'experience':{**payload(name='Other' if other else 'achZ'),'nameProof':proof(other)}})
            if other:self.assertFalse(panel.paused_context_ready)
        self.assertTrue(panel.paused_context_ready);self.assertIs(panel.tracker.run,run)
        self.assertEqual(panel.identity.reference.name,'ach2');self.assertEqual(len(panel.identity.reference.observations),1)
        self.assertEqual(panel.tracker.current.identity_key,key);self.assertEqual(run.exp,0)
        panel.toggle_pause()
        for n in range(1,7):
            self.now+=1;panel.feed({'atMs':int(self.now*1000),
                'experience':{**payload(2000+n*10,name='achZ'),'nameProof':proof()}})
        self.assertEqual(panel.tracker.current.character,'achZ');self.assertIs(panel.tracker.run,run)

    def test_visually_different_characters_remain_separate_after_spelling_refinement(self):
        from test_tracking_identity import proof
        panel=self.panel;panel.set_connected(True);panel.start()
        for n,name in enumerate(['ach2']+['achZ']*6):
            self.now+=1;panel.feed({'atMs':int(self.now*1000),
                'experience':{**payload(2000+n*10,name=name),'nameProof':proof()}})
        old=panel.tracker.run;key=panel.tracker.current.identity_key
        for n in range(2):
            self.now+=1;panel.feed({'atMs':int(self.now*1000),
                'experience':{**payload(3000+n*10,name='achZ'),'nameProof':proof(True)}})
        self.assertIsNot(panel.tracker.run,old)
        self.assertNotEqual(panel.tracker.current.identity_key,key)
        self.assertEqual(len(panel.history.rows()),1)
        self.assertEqual(panel.history.rows()[0]['character'],'achZ')
        self.assertEqual(panel.history.rows()[0]['reason'],'Character changed')

    def test_zero_indent_level_badge_does_not_reserve_a_spare_character(self):
        self.train();self.panel.resize(428,650);self.panel.show();self.app.processEvents()
        label=self.panel.level_label;m=label.contentsMargins()
        self.assertLessEqual(label.sizeHint().width(),label.fontMetrics().horizontalAdvance(label.text())+m.left()+m.right()+2)
    def test_median_maps_filter_sessions_and_separate_wallet_history(self):
        from price_lens.experience import Run
        p=self.panel
        for i, (gain,amount) in enumerate([(2,400),(4,600),(30,12000),(2,500),(2,500)]):
            row=Run(str(i),i,'Sam','Hunter','Subway','',30,30,seconds=300,progress=gain*2.5,
                    meso_seconds=300,meso_basis='wallet' if i==2 else 'pickups',mesos=int(amount*2.5))
            if i==3:row.gaps=1
            if i==4:row.end_level=31
            p.history.save(row)
        p.refresh_history()
        self.assertEqual(p.table.rowCount(),5)
        self.assertIn('Level changed',p.table.item(0,0).toolTip())
        p.compare_button.click()
        self.assertEqual(p.table.rowCount(),1)
        entry=p.views.map_rows[0]
        self.assertEqual((entry.count,entry.exp_minute,entry.mesos_minute),(3,2,250))
        self.assertEqual(p.table.item(0,0).data(Qt.ItemDataRole.UserRole)[2:],('120.00%/hr','15,000/hr'))
        self.assertEqual(p.history_records,[])
        p.history_button.click()
        self.assertEqual(p.table.rowCount(),5)


if __name__=="__main__":unittest.main()
