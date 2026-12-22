"""Exercise real local sockets with synthetic pixels, without any OS sharing requests."""
import os
from pathlib import Path
import tempfile
import time
import unittest
import sys
import uuid
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication, QEvent, QRect
from PySide6.QtGui import QColor, QGuiApplication, QImage
from PySide6.QtWidgets import QApplication

from price_lens.stream import CaptureServer, StreamClient, MAX_FRAME_BUFFER


class FakeCapture:
    def __init__(self):
        self.active = False
        self.starts = 0
        self.frame_rate = 10
        self.failure = ""

    def error(self):
        from PySide6.QtMultimedia import QScreenCapture
        return QScreenCapture.Error.CapturingNotSupported if self.failure else QScreenCapture.Error.NoError

    def errorString(self):
        return self.failure

    def setMaximumFrameRate(self, value):
        self.frame_rate = value

    def setScreen(self, screen):
        pass

    def isActive(self):
        return self.active

    def start(self):
        self.active = True
        self.starts += 1

    def stop(self):
        self.active = False


class FakeFrame:
    def __init__(self, image):
        self.image = image

    def toImage(self):
        return self.image


class LocalFrameTransportTests(unittest.TestCase):
    def test_repeated_full_display_frames_keep_flowing_after_throttle(self):
        rectangle = QRect(0, 0, 1920, 1029)
        self.client.start(rectangle, rectangle)
        self.until(lambda: all(target and target[0] == rectangle for target in self.server.clients.values()))
        image = QImage(rectangle.size(), QImage.Format.Format_RGBA8888)
        image.fill(QColor('#1678cc'))
        for count in range(8):
            self.until(lambda: all(not socket.bytesToWrite() for socket in self.server.clients))
            self.server.last_frame = 0
            self.server.on_frame(FakeFrame(image))
            self.until(lambda: len(self.received) > count)
        self.assertEqual(len(self.received), 8)
        self.assertEqual(self.received[-1][0].size(), image.size())
        self.assertEqual(self.client.socket.readBufferSize(), MAX_FRAME_BUFFER)

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        name = "ClassicPriceLens-test-" + uuid.uuid4().hex if sys.platform == "win32" else str(Path(self.directory.name) / "test-socket")
        self.patcher = patch("price_lens.stream.socket_name", return_value=name)
        self.patcher.start()
        self.screen_patcher = patch("price_lens.stream.screen_for_rectangle", return_value=self.app.primaryScreen())
        self.screen_patcher.start()
        self.server = CaptureServer(self.app)
        self.fake_capture = FakeCapture()
        self.server.capture = self.fake_capture
        self.client = StreamClient(Path(__file__).resolve().parents[1])
        self.received = []
        self.client.frame.connect(lambda image, captured: self.received.append((image, captured)))
        self.client.start(QRect(10, 0, 10, 6), QRect(0, 0, 30, 6))
        self.until(lambda: self.fake_capture.starts == 1)

    def until(self, predicate):
        end = time.monotonic() + 2
        while not predicate() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.001)
        self.assertTrue(predicate(), f"Local frame transport stalled: received={len(self.received)}, "
                        f"header={self.client.header_size}, payload={self.client.metadata}, "
                        f"buffered={self.client.socket.bytesAvailable()}, "
                        f"pending={[socket.bytesToWrite() for socket in self.server.clients]}")

    def tearDown(self):
        self.client.stop(keep_session=True)
        self.app.processEvents()
        self.server.close()
        self.client.deleteLater()
        self.server.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.patcher.stop()
        self.screen_patcher.stop()
        self.directory.cleanup()

    def image(self):
        image = QImage(30 if sys.platform == "linux" else 10, 6, QImage.Format.Format_RGBA8888)
        image.fill(QColor("#1234ab"))
        return image

    def test_qimage_memoryview_crosses_the_real_socket_without_png(self):
        self.server.on_frame(FakeFrame(self.image()))
        self.until(lambda: len(self.received) == 1)
        image, captured = self.received[0]
        self.assertEqual((image.width(), image.height()), (10, 6))
        self.assertEqual(image.pixelColor(4, 4), QColor("#1234ab"))
        self.assertLess(time.monotonic() - captured, 1)

    def test_crop_flag_follows_delivered_pixels_through_throttling_and_reselection(self):
        delivered = []
        self.client.frame.connect(lambda image, at: delivered.append(
            (image.width(), at, self.client.workspace_cropped)))
        workspace = QImage(30, 6, QImage.Format.Format_RGBA8888)
        workspace.fill(QColor('#1234ab'))
        display = workspace.copy(0, 0, 10, 6)
        with patch('price_lens.stream.sys') as platform:
            platform.platform = 'linux'
            self.assertIsNone(self.client.workspace_cropped)
            self.server.deliver_image(workspace, 1)
            self.until(lambda: len(delivered) == 1)
            self.assertEqual(delivered, [(10, 1, True)])
            self.client.next_delivery = time.monotonic() + 60
            self.server.deliver_image(display, 2)
            self.until(lambda: self.client.pending_frame is not None)
            self.assertIs(self.client.workspace_cropped, True)
            self.client.next_delivery = 0
            self.client.deliver_pending()
            self.assertEqual(delivered[-1], (10, 2, False))
            self.client.next_delivery = time.monotonic() + 60
            self.server.deliver_image(workspace, 3)
            self.until(lambda: self.client.pending_frame is not None)
            target = QRect(20, 0, 10, 6)
            self.client.start(target, QRect(0, 0, 30, 6))
            self.assertIsNone(self.client.pending_frame)
            self.assertIsNone(self.client.workspace_cropped)
            self.until(lambda: all(value[0] == target for value in self.server.clients.values()))
            self.assertEqual(len(delivered), 2)
            self.assertEqual(self.fake_capture.starts, 1)

    def test_old_and_invalid_metadata_do_not_inherit_crop_proof(self):
        with patch('price_lens.stream.sys') as platform:
            platform.platform = 'linux'
            socket = next(iter(self.server.clients))
            metadata = dict(width=10, height=6, screen=[10, 0, 10, 6])
            for n, flag in enumerate((True, None, False, 1), 1):
                data = dict(metadata, captured_at=n)
                if flag is not None:
                    data['workspace_cropped'] = flag
                self.client.next_delivery = 0
                self.server.send(socket, data, bytes(10 * 6 * 4))
                self.until(lambda: len(self.received) == n)
                self.assertIs(self.client.workspace_cropped, flag if type(flag) is bool else None)
            self.server.send(socket, dict(metadata, screen=[0, 0, 10, 6], captured_at=5,
                                          workspace_cropped=True), bytes(10 * 6 * 4))
            self.server.send(socket, dict(metadata, captured_at=6, workspace_cropped=False),
                             bytes(10 * 6 * 4))
            self.until(lambda: len(self.received) == 5)
            self.assertEqual([stamp for _, stamp in self.received], [1, 2, 3, 4, 6])
            self.assertIs(self.client.workspace_cropped, False)
            self.client.stop(keep_session=True)
            self.assertIsNone(self.client.workspace_cropped)

    def test_non_linux_capture_has_no_workspace_flag(self):
        with patch('price_lens.stream.sys') as platform:
            platform.platform = 'win32'
            image = QImage(10, 6, QImage.Format.Format_RGBA8888)
            image.fill(QColor('#1234ab'))
            self.server.deliver_image(image, 1)
            self.until(lambda: len(self.received) == 1)
            self.assertIsNone(self.client.workspace_cropped)

    def test_disconnected_display_is_rejected_without_delivering_another_monitor(self):
        messages=[];self.client.status.connect(messages.append)
        with patch('price_lens.stream.screen_for_rectangle',return_value=None):
            self.client.start(QRect(300,0,10,6),QRect(0,0,310,6))
            self.until(lambda:any('no longer available' in message for message in messages))
        self.assertTrue(all(value is None for value in self.server.clients.values()))
        self.server.on_frame(FakeFrame(self.image()))
        self.app.processEvents()
        self.assertEqual(self.received,[])

    def test_slow_consumer_drops_older_frames_instead_of_queuing_them(self):
        self.server.on_frame(FakeFrame(self.image()))
        self.server.last_frame = 0
        self.server.on_frame(FakeFrame(self.image()))
        self.until(lambda: len(self.received) == 1)
        self.assertEqual(len(self.received), 1)

    def test_delivery_interval_keeps_only_the_newest_completed_frame(self):
        self.server.on_frame(FakeFrame(self.image()))
        self.until(lambda:len(self.received)==1)
        self.client.next_delivery=time.monotonic()+.2
        for colour in ('#cc4455','#4488cc','#55cc88'):
            self.until(lambda:all(not socket.bytesToWrite() for socket in self.server.clients))
            self.server.last_frame=0
            image=self.image();image.fill(QColor(colour));self.server.on_frame(FakeFrame(image))
            self.until(lambda:all(not socket.bytesToWrite() for socket in self.server.clients))
            self.app.processEvents()
        self.assertEqual(len(self.received),1)
        self.until(lambda:len(self.received)==2)
        self.assertEqual(self.received[-1][0].pixelColor(0,0),QColor('#55cc88'))
        self.assertIsNone(self.client.pending_frame)

    def test_interleaved_tiles_do_not_replace_or_redirect_display_packets(self):
        images=[]
        self.client.pickup.connect(lambda *args:images.append(args))
        self.client.set_pickup_sampling(True)
        rects=[QRect(6,2,4,4),QRect(2,4,4,2),QRect(0,0,2,2),QRect(2,2,2,2)]
        self.client.configure_pickups(('test',1),(10,6),rects)
        self.until(lambda:bool(self.server.pickup_regions))
        image=self.image()
        offset=10 if sys.platform=='linux' else 0
        image.setPixelColor(6+offset,2,QColor('red'))
        image.setPixelColor(2+offset,4,QColor('blue'))
        # Use the local socket and real helper packing on a synthetic frame.
        with patch('price_lens.stream.time.monotonic',return_value=100):
            self.server.on_frame(FakeFrame(image))
        self.until(lambda:len(self.received)==1)
        with patch('price_lens.stream.time.monotonic',return_value=100.05):
            self.server.on_frame(FakeFrame(image))
        self.until(lambda:len(images)==1)
        key,tiles,stamp=images[0]
        self.assertEqual((key,stamp),(('test',1),100.05))
        self.assertEqual(tiles[0].pixelColor(0,0),QColor('red'))
        self.assertEqual(tiles[1].pixelColor(0,0),QColor('blue'))
        self.assertEqual(len(self.received),1)
        self.client.set_pickup_sampling(False)
        self.until(lambda:not self.server.pickup_regions)
        self.assertEqual(self.fake_capture.starts,1)

    def test_packed_workspace_tiles_equal_qt_conversion_and_release_the_frame(self):
        from PySide6.QtMultimedia import QVideoFrame
        from price_lens.pickup_transport import PickupRegions,packed_tiles
        target=QRect(13,2,12,9)
        plan=PickupRegions(1,(12,9),(QRect(0,0,3,4),QRect(5,1,6,7),QRect(2,4,5,2),QRect(1,7,4,2)))
        for fmt in (QImage.Format.Format_RGB32,QImage.Format.Format_ARGB32,
                    QImage.Format.Format_RGBA8888,QImage.Format.Format_RGBX8888):
            image=QImage(48,16,fmt)
            for x in range(image.width()):
                for y in range(image.height()):
                    image.setPixelColor(x,y,QColor(x*5,y*13,127))
            frame=QVideoFrame(image)
            actual=packed_tiles(frame,plan,lambda view:target)
            self.assertFalse(frame.isMapped())
            self.assertEqual(actual,plan.pack(frame.toImage(),-target.topLeft()))
            frame.setMirrored(True)
            self.assertIsNone(packed_tiles(frame,plan,lambda view:target))
            self.assertFalse(frame.isMapped())

    def test_adaptive_activity_is_bound_to_one_plan_and_never_reselects(self):
        self.client.set_pickup_sampling(True)
        self.client.configure_pickups(('same',),(10,6),[QRect(0,0,2,2)]*4)
        self.until(lambda:bool(self.server.pickup_regions))
        sock=next(iter(self.server.clients))
        self.client.pickup_activity(dict(valid=True,lines=[dict(key='mesos:1',kind='meso')]),1000,0,0)
        self.until(lambda:self.server.pickup_rates.get(sock)==60)
        self.assertEqual(self.server.client_rates[sock],10)
        self.assertEqual(self.fake_capture.starts,1)
        self.client.pickup_activity(dict(valid=True,lines=[]),1100,3,140)
        self.until(lambda:self.server.pickup_rates.get(sock)==15)
        self.client.configure_pickups(('new',),(10,6),[QRect(0,0,2,2)]*4)
        self.until(lambda:sock not in self.server.pickup_rates)
        self.client.socket.write(b'{"pickup_revision":1,"pickup_fps":60}\n')
        self.client.set_paused(True)
        self.until(lambda:sock in self.server.paused_clients)
        self.assertFalse(self.server.pickup_rates)

    def test_intermediate_sample_waits_for_its_throttled_full_frame(self):
        events=[]
        self.client.frame.connect(lambda _,at:events.append(('full',at)))
        self.client.pickup.connect(lambda key,tiles,at:events.append(('pickup',at)))
        self.client.set_pickup_sampling(True)
        boxes=[QRect(1,1,2,2)]*4
        self.client.configure_pickups(('same',),(10,6),boxes)
        self.until(lambda:bool(self.server.pickup_regions))
        self.client.next_delivery=time.monotonic()+5
        image=self.image()
        self.server.deliver_image(image,23.)
        self.until(lambda:self.client.pending_frame is not None)
        socket=next(iter(self.server.clients))
        self.server.send_tiles(socket,image,image.rect().topLeft(),23.05)
        self.until(lambda:self.client.pending_pickup is not None)
        self.assertFalse(events)
        self.client.next_delivery=0
        self.client.deliver_pending()
        self.assertEqual(events,[('full',23.),('pickup',23.05)])
        self.assertIsNone(self.client.pending_pickup)

    def test_overtaken_full_frame_keeps_only_guarded_receipt_samples(self):
        events=[]
        self.client.pickup.connect(lambda context,tiles,at:events.append(
            (context,tiles[0].pixelColor(0,0).name(),at)))
        self.client.set_pickup_sampling(True)
        self.client.configure_pickups(('same',),(10,6),[QRect(0,0,2,2)]*4)
        self.until(lambda:bool(self.server.pickup_regions))
        self.client.workspace_cropped=True if sys.platform=='linux' else None
        self.client.next_delivery=time.monotonic()+5
        old=self.image()
        old.fill(QColor('#336699'))
        now=time.monotonic()
        self.server.deliver_image(old,now-.10)
        self.until(lambda:self.client.pending_frame is not None)
        socket=next(iter(self.server.clients))
        self.server.send_tiles(socket,old,old.rect().topLeft(),now-.05)
        self.until(lambda:self.client.pending_pickup is not None)
        self.server.deliver_image(self.image(),now)
        self.until(lambda:self.client.pending_frame[2]==now)
        self.assertEqual(events,[(('same',),'#336699',now-.10),(('same',),'#336699',now-.05)])
        self.assertFalse(self.received)
        self.client.configure_pickups(('changed',),(10,6),[QRect(0,0,2,2)]*4)
        self.client.offer_displaced_pickup((10,6),now+.1,self.client.workspace_cropped)
        self.assertEqual(len(events),2)
        self.client.next_delivery=0
        self.client.deliver_pending()
        self.assertEqual([t for _,t in self.received],[now])
        self.assertEqual(len(events),2)

    def test_oversized_and_foreign_screen_tile_requests_are_invalid(self):
        from price_lens.pickup_transport import PickupRegions
        boxes=[[0,0,640,255],[0,0,196,22],[0,0,30,3],[0,0,30,14]]
        spec=dict(revision=1,dimensions=[1920,1080],boxes=boxes)
        request=PickupRegions.parse(spec)
        self.assertLess(request.byte_count,700000)
        self.assertIsNone(request.unpack(b'too short'))
        for box in ([0,0,641,255],[1910,100,640,255],[-1,0,20,20],[True,0,1,1]):
            self.assertIsNone(PickupRegions.parse(dict(spec,boxes=[box,*boxes[1:]])))

    def test_training_rate_changes_without_screen_reselection_or_resuming_pause(self):
        self.client.set_pickup_sampling(True)
        self.until(lambda:self.fake_capture.frame_rate == 10)
        self.assertAlmostEqual(self.client.delivery_interval, .10)
        self.assertEqual(self.client.subscription['maximum_fps'], 10)
        self.client.set_paused(True)
        self.until(lambda:self.fake_capture.frame_rate == 1)
        self.client.set_pickup_sampling(False)
        self.assertTrue(self.client.paused)
        self.assertAlmostEqual(self.client.delivery_interval, .15)
        self.assertAlmostEqual(self.client.subscription['maximum_fps'], 1/.15)
        self.client.set_paused(False)
        self.until(lambda:abs(self.fake_capture.frame_rate-1/.15)<.01)
        self.assertEqual(self.fake_capture.starts, 1)

    def test_new_ui_connection_reuses_the_existing_sharing_session(self):
        self.client.stop(keep_session=True)
        self.until(lambda: not self.server.clients)
        self.client.start(QRect(10, 0, 10, 6), QRect(0, 0, 30, 6))
        self.until(lambda: bool(self.server.clients) and all(self.server.clients.values()))
        self.assertEqual(self.fake_capture.starts, 1)
        self.server.last_frame = 0
        self.server.on_frame(FakeFrame(self.image()))
        self.until(lambda: len(self.received) == 1)

    def test_pause_resume_keeps_the_same_session_and_skips_frame_delivery(self):
        self.client.set_paused(True)
        self.until(lambda: len(self.server.paused_clients) == 1)
        self.assertEqual(self.fake_capture.frame_rate, 1)
        self.server.on_frame(FakeFrame(self.image()))
        self.app.processEvents()
        self.assertEqual(self.received, [])
        self.assertTrue(self.fake_capture.isActive())
        self.assertFalse(self.server.idle.isActive())
        self.client.start(QRect(10, 0, 10, 6), QRect(0, 0, 30, 6))
        self.until(lambda: not self.server.paused_clients)
        self.server.on_frame(FakeFrame(self.image()))
        self.until(lambda: len(self.received) == 1)
        self.assertAlmostEqual(self.fake_capture.frame_rate, min(10,1/max(.1,self.client.delivery_interval)))
        self.assertEqual(self.fake_capture.starts, 1)

    def test_constructor_failure_is_reported_without_waiting_for_a_missing_signal(self):
        self.fake_capture.active = False
        self.fake_capture.failure = "Capturing is not supported on this platform"
        statuses = []
        self.client.status.connect(statuses.append)
        self.client.send_subscription()
        self.until(lambda: any(message.startswith("OS capture:") for message in statuses))
        self.assertIn(self.fake_capture.failure, statuses[-1])
        self.assertEqual(self.fake_capture.starts, 1)


class CaptureStartupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.folder = Path(self.directory.name)
        self.name = "ClassicPriceLens-startup-test-" + uuid.uuid4().hex
        self.paths = patch("price_lens.stream.socket_name", return_value=self.name)
        self.cache = patch("price_lens.stream.cache_directory", return_value=self.folder)
        self.paths.start()
        self.cache.start()
        self.client = StreamClient(Path(__file__).resolve().parents[1])
        self.statuses = []
        self.client.status.connect(self.statuses.append)

    def tearDown(self):
        self.client.stop(keep_session=True)
        self.client.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.paths.stop()
        self.cache.stop()
        self.directory.cleanup()

    def until_stopped(self):
        end = time.monotonic() + 2
        while self.client.active and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.001)
        self.assertFalse(self.client.active)
        self.assertFalse(self.client.retry_timer.isActive())
        self.assertFalse(self.client.connect_timer.isActive())

    def test_failed_launch_reports_an_error_and_stops_retrying(self):
        with patch.object(self.client.launcher, "startDetached", return_value=False) as launch:
            self.client.start(QRect(0, 0, 10, 10), QRect(0, 0, 10, 10))
            self.until_stopped()
            launch.assert_called_once()
        self.assertTrue(any("helper could not start" in message for message in self.statuses))

    def test_missing_helper_has_a_deadline_before_any_os_chooser(self):
        self.client.connect_timer.setInterval(25)
        with patch.object(self.client.launcher, "startDetached", return_value=True) as launch:
            self.client.start(QRect(0, 0, 10, 10), QRect(0, 0, 10, 10))
            self.until_stopped()
            launch.assert_called_once()
        self.assertTrue(any("helper did not connect" in message for message in self.statuses))
