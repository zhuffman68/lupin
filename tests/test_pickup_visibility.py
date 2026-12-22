"""Margin obstruction and diagnostic captures, using generated local pixels only."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile
import zlib

from PySide6.QtCore import QRect
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QVBoxLayout

from price_lens.pickup_visibility import PickupMask
from price_lens.pickup_replay import PickupReplay, add_replay_controls
from price_lens.reader_metrics import ReaderMetrics
from price_lens.tracking_identity import TrackingIdentity
from test_tracking_identity import proof
from test_pickup_arrivals import line, packet


class PickupMarginTests(unittest.TestCase):
    area = QRect(710,340,640,255)

    def test_clear_lane_retains_absolute_geometry_and_discards_cut_names(self):
        mask = PickupMask.for_area(self.area, [QRect(10,10,10,10), QRect(500,400,460,120)])
        self.assertEqual(mask.left,253)
        image = QImage(640,255,QImage.Format.Format_RGBA8888)
        image.fill(0xffffffff)
        mask.apply(image)
        self.assertEqual(image.pixelColor(252,50).red(),0)
        self.assertEqual(image.pixelColor(253,50).red(),255)
        clipped = line(65,142)
        clipped['rect']['x'] = 262
        receipt = line(42)
        result = mask.filter(packet(clipped,receipt))
        self.assertEqual(result,packet(receipt,partial=True))
        self.assertEqual(mask.filter(packet(clipped)),packet(partial=True))
        self.assertEqual(mask.filter(packet(receipt)),packet(receipt))

    def test_scaled_receipt_obstruction_uses_physical_coordinates(self):
        mask=PickupMask(left=260)
        row=line(65,80)
        row['rect']['x']=180
        row['screenRect']=dict(x=360,y=160,width=200,height=22)
        self.assertEqual(mask.filter(packet(row)),packet(row))
        row['screenRect']['x']=265
        self.assertEqual(mask.filter(packet(row)),packet(partial=True))

    def test_hold_for_newest_stack_or_ambiguous_coverage(self):
        self.assertIsNone(PickupMask.for_area(self.area,[QRect(1190,400,140,100)]))
        self.assertIsNone(PickupMask.for_area(self.area,[self.area]))
        top = PickupMask.for_area(self.area,[QRect(1120,280,450,100)])
        self.assertTrue(top.top)
        self.assertEqual(top.filter(packet()),packet(partial=True))
        self.assertEqual(top.filter(packet(line(65,top.top),line(42))),packet(line(42),partial=True))
        self.assertEqual(PickupMask.for_area(self.area,[]),PickupMask())


class PickupReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dialog = QDialog()
        self.buffer = PickupReplay(self.dialog)
        self.addCleanup(self.dialog.deleteLater)
        self.addCleanup(self.buffer.disable)
        self.identity = TrackingIdentity()
        self.identity.accept(self.identity.prepare({'character':'Private','nameProof':proof()}),0)
        self.metrics = ReaderMetrics()
        self.image = QImage(640,255,QImage.Format.Format_RGBA8888)
        self.image.fill(0xff5588aa)

    def add(self, context=(1,2)):
        self.buffer.offer(self.image,time.monotonic(),context,proof())
        self.buffer.job.result(timeout=2)
        self.buffer.expire()

    def test_controls_opt_in_only_and_mismatched_identity_rejected(self):
        add_replay_controls(self.dialog,QVBoxLayout(self.dialog),self.buffer,lambda:self.identity,self.metrics)
        box = self.dialog.findChild(QCheckBox)
        self.assertFalse(box.isChecked())
        self.buffer.offer(self.image,time.monotonic(),(1,2),proof())
        self.assertIsNone(self.buffer.job)
        box.click()
        for bad in (None, proof(True)):
            self.buffer.offer(self.image,time.monotonic(),(1,2),bad)
            self.assertIsNone(self.buffer.job)
        self.add()
        self.assertEqual(len(self.buffer.frames),1)
        box.click()
        self.assertFalse(self.buffer.frames)
        self.assertFalse(self.buffer.timer.isActive())

    def test_lifetime_size_limit_context_and_explicit_private_export(self):
        b = self.buffer
        b.enable(lambda:self.identity)
        self.add()
        b.MAX_BYTES = b.size+1
        self.add()
        self.assertEqual(len(b.frames),1)
        self.metrics.record('pickup.submitted')
        self.metrics.record('overlay.paint')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'record.zip'
            self.assertTrue(b.save(path,self.metrics))
            if os.name != 'nt':
                self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with zipfile.ZipFile(path) as saved:
                doc = json.loads(saved.read('manifest.json'))
                self.assertEqual(doc['counters'],{'pickup.submitted':1})
                self.assertNotIn('Private',str(doc))
                self.assertEqual(zlib.decompress(saved.read(doc['frames'][0]['file'])),bytes(self.image.constBits()))
        b.offer(self.image,time.monotonic(),(1,3),None)
        self.assertFalse(b.frames)
        self.add()
        with patch('price_lens.pickup_replay.time.monotonic', return_value=time.monotonic()+31):
            b.expire()
        self.assertFalse(b.frames)
        self.assertEqual(b.size,0)
