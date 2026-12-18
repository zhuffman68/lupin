"""Static image caching against an isolated HTTP server; no public network calls."""
from collections import Counter
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import os,tempfile,threading,time,unittest
from unittest.mock import patch
from PySide6.QtCore import QBuffer,QIODevice,QSize
from PySide6.QtGui import QImage,QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QListWidget,QListWidgetItem
from price_lens.domain import Item
from price_lens.thumbnails import ItemImage,ThumbnailCache,ThumbnailReveals,art_icon,decode,placeholder_icon,source_url


class ThumbnailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');cls.app=QApplication.instance() or QApplication([])
        image=QImage(32,32,QImage.Format.Format_RGBA8888);image.fill(QColor('#d9ad66'))
        buffer=QBuffer();buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG');cls.png=bytes(buffer.data())

    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.calls=Counter();calls=self.calls;png=self.png
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                calls[self.path]+=1
                data=png if not self.path.endswith('00000009.png') else b'not found'
                self.send_response(200 if data==png else 404);self.end_headers()
                try:self.wfile.write(data)
                except BrokenPipeError:pass
            def log_message(self,*args):pass
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.cache=ThumbnailCache(Path(self.folder.name),base_url=f'http://127.0.0.1:{self.server.server_port}/')

    def tearDown(self):
        self.cache.close();self.cache.media.pool.shutdown(wait=True);self.cache.deleteLater();self.app.processEvents()
        self.server.shutdown();self.server.server_close();self.thread.join();self.folder.cleanup()

    def wait(self,predicate):
        deadline=time.monotonic()+5
        while not predicate():
            self.assertLess(time.monotonic(),deadline);QTest.qWait(5)

    def test_exact_game_id_cache_avoids_repeated_or_restart_requests(self):
        item=Item(1302000,'Sword');self.cache.observe([item]);self.wait(lambda:not self.cache.active)
        self.assertFalse(self.cache.image(item.game_id).isNull())
        for _ in range(100):self.cache.observe([item])
        self.assertEqual(sum(self.calls.values()),1)
        other=ThumbnailCache(Path(self.folder.name),base_url=f'http://127.0.0.1:{self.server.server_port}/')
        try:
            other.observe([item]);self.wait(lambda:not other.image(item.game_id).isNull());self.assertFalse(other.media.active)
            self.assertEqual(sum(self.calls.values()),1)
        finally:other.close();other.media.pool.shutdown(wait=True);other.deleteLater()

    def test_missing_images_keep_the_negative_cache_for_its_full_interval(self):
        item=Item(9,'Missing');self.cache.observe([item]);self.wait(lambda:not self.cache.active)
        for _ in range(100):self.cache.observe([item])
        self.assertEqual(sum(self.calls.values()),1);self.assertTrue(self.cache.image(9).isNull())

    def test_only_two_requests_run_and_a_changed_query_discards_queued_images(self):
        peaks=[];get=self.cache.media.manager.get
        def measured(request):
            peaks.append(len(self.cache.media.active)+len(self.cache.media.processing)+1)
            return get(request)
        self.cache.media.manager.get=measured
        self.cache.observe([Item(i,str(i)) for i in range(1,11)])
        self.wait(lambda:sum(self.calls.values())>=2)
        self.assertLessEqual(max(peaks),2)
        requests=len(peaks)
        self.cache.observe([]);self.assertFalse(self.cache.queue)
        self.wait(lambda:not self.cache.active)
        QTest.qWait(30)
        # An already-started GET can reach the server after abort(), depending
        # on scheduling. Cancellation must prevent new client requests.
        self.assertEqual(len(peaks),requests)

    def test_source_and_decoder_reject_non_item_ids_and_oversize_inputs(self):
        self.assertEqual(source_url(1302000),'https://osmsdataexplorer.com/data/current/images/items/01302000.png')
        for value in (-1,True,'1302000'):
            with self.assertRaises(ValueError):source_url(value)
        self.assertTrue(decode(b'<svg>not an item</svg>').isNull())
        huge=bytearray(self.png);huge[16:20]=(4000).to_bytes(4,'big');self.assertTrue(decode(huge).isNull())


class ArtworkMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.addCleanup(self.app.setProperty,'reduceMotion',self.app.property('reduceMotion'))
        self.app.setProperty('reduceMotion',False)
        self.image=QImage(16,16,QImage.Format.Format_RGBA8888)
        self.image.fill(QColor('#c6904b'))

    def test_late_card_art_keeps_its_placeholder_and_slot_on_the_first_frame(self):
        picture=ItemImage()
        self.addCleanup(picture.close)
        picture.show();self.app.processEvents()
        before=picture.grab().toImage()
        picture.set_image(self.image,animate=True)
        self.assertEqual(picture.grab().toImage(),before)
        picture.animation.setCurrentTime(picture.animation.duration())
        self.assertEqual(picture.grab().toImage().size(),before.size())
        self.assertNotEqual(picture.grab().toImage(),before)
        picture.set_image(QImage())
        picture.set_image(self.image)
        self.assertEqual(picture.alpha,1.0)

    def test_visible_rows_share_one_clock_and_hide_settles_their_art(self):
        view=QListWidget()
        self.addCleanup(view.close)
        view.setIconSize(QSize(32,32))
        view.addItems(('One','Two'))
        view.resize(200,150);view.show();self.app.processEvents()
        clock=ThumbnailReveals(view)
        placeholder=placeholder_icon(32,1.0)
        art=art_icon(self.image,32,1.0)
        with patch('price_lens.thumbnails.time.monotonic',return_value=1.0):
            for row in range(view.count()):
                item=view.item(row)
                item.setIcon(clock.icon(view.indexFromItem(item),art,placeholder))
        icon=view.item(0).icon()
        self.assertEqual(icon.pixmap(32,32).toImage(),placeholder.pixmap(32,32).toImage())
        self.assertEqual(len(clock.pending),2)
        self.assertTrue(clock.timer.isActive())
        view.hide()
        self.assertFalse(clock.pending)
        self.assertFalse(clock.timer.isActive())
        self.assertEqual(icon.pixmap(32,32).toImage(),art.pixmap(32,32).toImage())
