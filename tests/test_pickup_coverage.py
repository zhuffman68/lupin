"""Exercise pickup diagnostics separately from currency and item accounting."""
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

from price_lens.experience import Run
from price_lens.experience_ui import ExperiencePanel, pickup_history_note
from price_lens.mesos import PickupTracker
from test_experience import payload
from test_pickup_arrivals import experience, line, loot, packet, unknown


class PickupCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tracker = PickupTracker()

    def send(self, at, *rows, partial=False):
        self.tracker.ingest(packet(*rows, partial=partial), at)

    def test_fade_and_new_exp_cycle_cannot_count_as_lost_coverage(self):
        self.send(0)
        self.send(.15, line(36))
        self.send(.30, line(36))
        for n in range(4):
            self.send(.45 + .15*n, unknown(f'fade-{n}'), partial=True)
        self.send(1.05, experience(142), experience(156, party=True))
        self.send(1.20, experience(128, party=True))
        self.send(1.35, unknown('scenery', 30), partial=True)
        result = self.tracker.checkpoint(final=True)
        self.assertEqual(result['mesos'], 36)
        self.assertEqual(result['pickup_gaps'], 0)
        self.assertEqual(result['pickup_unconfirmed'], 0)

    def test_cover_timeout_and_context_loss_count_once_until_readable(self):
        t = self.tracker
        t.ingest({'covered': True}, .05)  # No established coverage yet.
        t.note_interruption()
        self.assertEqual(t.gaps, 0)
        self.send(.15)
        t.note_interruption()
        for at in (.3, .45, .60):
            t.ingest({'covered': True}, at)
        self.send(.75, unknown('faint'), partial=True)
        t.interrupt(lost=True)
        t.interrupt(lost=True)
        self.send(3, line(999))
        self.send(3.2, line(999))
        self.assertEqual((t.gaps, t.gain), (1, 0))
        t.ingest({'covered': True}, 3.3)
        self.assertEqual(t.checkpoint()['pickup_gaps'], 2)
        t.ingest({'covered': True}, 3.45)
        self.assertEqual(t.checkpoint()['pickup_gaps'], 0)
        self.send(3.6)
        self.send(5.11, line(42))
        self.send(5.30, line(42))
        self.assertEqual((t.gaps, t.gain), (3, 0))
        self.assertEqual(t.checkpoint()['pickup_gaps'], 1)

    def test_expired_pending_receipt_is_reported_once_without_estimating_quantity(self):
        self.send(0)
        self.send(.15, loot('Arrows for Bows', 25, category='use'))
        for n in range(1, 17):
            self.send(.15 + .15*n, unknown(f'background-{n}'), partial=True)
        self.send(3)
        self.send(3.2)
        result = self.tracker.checkpoint(final=True)
        self.assertEqual(result['pickup_unconfirmed'], 1)
        self.assertEqual(result['item_quantity'], 0)
        self.assertEqual(result['pickup_gaps'], 0)
        self.assertEqual(self.tracker.checkpoint(final=True)['pickup_unconfirmed'], 0)

    def test_pending_receipt_survives_map_checkpoint_and_temporary_occlusion(self):
        self.send(0)
        self.send(.15, line(45))
        self.send(.30, unknown('meso-pixels-45'), partial=True)
        first = self.tracker.checkpoint()
        self.assertEqual((first['pickup_gaps'], first['pickup_unconfirmed']), (0, 0))
        self.send(.45, line(45))
        second = self.tracker.checkpoint(final=True)
        self.assertEqual(second['mesos'], 45)
        self.assertEqual(second['pickup_unconfirmed'], 0)

    def test_partial_start_pause_and_resume_never_invent_an_interruption(self):
        self.send(0, line(100))
        self.send(.15, line(100, 142), line(45))
        self.tracker.pause(True)
        self.tracker.pause(False)
        self.send(10, line(100, 142), line(45))
        self.send(10.2, line(100, 142), line(45))
        result = self.tracker.checkpoint(final=True)
        self.assertEqual((result['pickup_gaps'], result['pickup_unconfirmed']), (0, 1))
        self.assertEqual(result['mesos'], 0)
        self.tracker.reset()
        self.send(10.4, unknown('startup'), partial=True)
        self.tracker.interrupt(lost=True)
        self.assertEqual(self.tracker.checkpoint(final=True)['pickup_gaps'], 0)


class PickupCoverageUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.clock = 1000.0
        self.time = patch('price_lens.experience_ui.time.monotonic', lambda: self.clock)
        self.time.start()
        self.addCleanup(self.time.stop)
        self.panel = ExperiencePanel(Path(temp.name) / 'sessions.sqlite')
        self.panel.set_connected(True)
        self.panel.start()
        self.panel.feed({'atMs': 1000000, 'experience': payload()})
        self.send(packet())

    def tearDown(self):
        self.panel.close_session()
        self.panel.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def send(self, data, *, after=.15):
        self.clock += after
        self.panel.feed(dict(atMs=round(self.clock*1000), pickupsRead=True, pickups=data))

    def test_fading_ink_is_quiet_and_sustained_unreadability_is_reported(self):
        p = self.panel
        for n in range(10):
            self.send(packet(unknown(f'fade-{n}'), partial=True))
            self.assertNotIn('Reading pickup', p.state.text())
        self.send(packet(unknown('still-faded'), partial=True), after=.2)
        self.assertIn('Reading pickup', p.state.text())
        self.send(packet())
        self.assertNotIn('Reading pickup', p.state.text())
        p.set_pickup_issue('worker_timeout')
        p.set_pickup_issue('worker_unavailable')
        self.send(packet(), after=2)
        self.assertEqual(p.mesos.gaps, 1)
        self.assertNotIn('gap', p.state.text().lower())
        self.assertNotIn('gap', p.overlay_rows()[1]['status'].lower())

    def test_manual_pause_and_context_loss_are_distinct(self):
        p = self.panel
        p.set_connected(False, reason='reading-paused')
        self.assertEqual(p.mesos.gaps, 0)
        p.set_connected(True)
        for _ in range(2):
            self.clock += .2
            p.feed({'atMs': round(self.clock*1000), 'experience': payload()})
        self.send(packet())
        self.assertFalse(p.recognition_held)
        p.set_connected(False)
        p.interrupt_context()
        self.assertEqual(p.mesos.gaps, 1)

    def test_early_stop_saves_confirmed_mesos_without_inventing_exp_time(self):
        self.send(packet(line(45)))
        self.send(packet(line(45)))
        self.panel.stop()
        self.panel.close_session()
        row, = self.panel.history.rows()
        self.assertEqual((row['seconds'], row['mesos'], row['reason']), (0, 45, 'Stopped'))
        self.assertAlmostEqual(row['session_seconds'], .45)
        self.assertEqual(row['pickup_unconfirmed'], 0)

    def test_early_close_saves_item_only_run_once(self):
        self.send(packet(loot('Blue Potion', 2, category='use')))
        self.send(packet(loot('Blue Potion', 2, category='use')))
        self.panel.close_session()
        self.panel.close_session()
        row, = self.panel.history.rows()
        self.assertEqual((row['item_quantity'], row['mesos'], row['reason']), (2, 0, 'App closed'))
        self.assertEqual(row['items_picked_up'][0]['name'], 'Blue Potion')

    def test_empty_exp_baseline_still_discards_an_empty_watch(self):
        self.panel.stop()
        self.assertEqual(self.panel.history.rows(), [])

    def test_history_and_csv_describe_new_counts_and_keep_legacy_values(self):
        p = self.panel
        p.history.save(Run('older', 1, 'Hero', 'Warrior', 'Old map', '', 20, 20,
                           seconds=30, meso_basis='pickups', pickup_gaps=747))
        self.send(packet(line(50)))
        self.send(packet(line(50)))
        self.send(dict(valid=False, covered=True))
        self.send(packet())
        self.send(packet(line(37)))
        self.clock += .2
        p.feed({'atMs':round(self.clock*1000), 'experience':payload(2005)})
        p.stop()
        recent, legacy = p.history.rows()
        self.assertEqual((recent['mesos'], recent['pickup_gaps'], recent['pickup_unconfirmed']), (50, 1, 1))
        self.assertIn('Pickup interruptions · 1', p.table.item(0, 0).toolTip())
        self.assertIn('Unconfirmed pickup readings · 1', p.table.item(0, 0).toolTip())
        self.assertIn('Legacy pickup warnings · 747', p.table.item(1, 0).toolTip())
        self.assertNotIn('interruptions', pickup_history_note(legacy))
        self.assertIn('wallet', pickup_history_note({'meso_basis':'wallet'}))
        path = p.history.path.with_suffix('.csv')
        p.history.export(path)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            fresh, old = list(csv.DictReader(stream))
        self.assertEqual(fresh['pickup_gap_basis'], 'interruptions')
        self.assertEqual(fresh['pickup_unconfirmed'], '1')
        self.assertEqual(old['pickup_gap_basis'], 'legacy_warnings')
        self.assertEqual(old['pickup_gaps'], '747')
        self.assertEqual(old['pickup_unconfirmed'], '')
