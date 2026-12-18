"""Real OCR of portable synthetic pickup rasters; no private game frames."""
import json,os,subprocess,tempfile,unittest
from pathlib import Path
from random import Random
from PySide6.QtGui import QColor, QImage, QPainter
from price_lens.mesos import PickupTracker
from price_lens.platform_paths import reader_binary

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=Path(__file__).resolve().parent/'fixtures/pickups'


class PickupReaderTests(unittest.TestCase):
    def fixture(self, name):
        image=QImage(str(FIXTURES/name))
        self.assertFalse(image.isNull(),'Missing synthetic pickup fixture: '+name)
        return image

    def read_images(self, images):
        binary=reader_binary(ROOT)
        if not binary.exists():self.skipTest('Build the native reader first')
        with tempfile.TemporaryDirectory() as folder:
            requests=[]
            for index,image in enumerate(images):
                path=Path(folder)/f'capture-{index}.png';image.save(str(path))
                requests.append({'path':str(path),'pickups_only':True,'at_ms':1000+index*200})
            result=subprocess.run([str(binary)],input=''.join(json.dumps(row)+'\n' for row in requests),
                text=True,capture_output=True,check=True,timeout=30,
                env={**os.environ,'RAYON_NUM_THREADS':'1','RTEN_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
        return [json.loads(line)['pickups'] for line in result.stdout.splitlines()]

    def test_small_outlined_lines_keep_same_amount_as_distinct_rows_and_cache(self):
        binary=reader_binary(ROOT)
        if not binary.exists():self.skipTest('Build the native reader first')
        image=self.fixture('same-amount-sizes.png')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'synthetic.png';image.save(str(path))
            request={'path':str(path),'pickups_only':True}
            result=subprocess.run([str(binary)],input=''.join(json.dumps({**request,'at_ms':n})+'\n' for n in (1000,1200,1400,1600)),
                text=True,capture_output=True,check=True,timeout=20,
                env={**os.environ,'RAYON_NUM_THREADS':'1','RTEN_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
        # A cold time-bounded job may defer older rows. Once visited, every
        # unchanged native-size row must reuse recognition and retain geometry.
        first,second=[json.loads(line) for line in result.stdout.splitlines()][-2:]
        self.assertEqual([row['mesos'] for row in first['pickups']['lines']],[29,29,29])
        self.assertEqual(first['pickups'],second['pickups']);self.assertEqual(second['atMs'],1600)
        self.assertNotIn('shop',second);self.assertNotIn('experience',second)
        self.assertEqual(first['pickups']['state'],'readable')
        self.assertTrue(all(row['kind']=='meso' and row['visualKey'] for row in first['pickups']['lines']))
        self.assertEqual(len({row['rect']['y'] for row in first['pickups']['lines']}),3)

    def test_classic_item_receipt_has_literal_name_and_quantity_without_currency(self):
        result=self.read_images([self.fixture('classic-anchors.png')]*4)[-1]
        self.assertEqual([row['kind'] for row in result['lines']],['exp','party_exp','item','meso'])
        self.assertEqual([row['mesos'] for row in result['lines']],[None,None,None,29])
        self.assertEqual(result['lines'][2]['item'],
                         {'name': 'Green Mushroom', 'category': 'etc', 'quantity': 1})
        self.assertEqual(result['state'],'readable')

    def test_textured_scenery_preserves_right_aligned_pickup_receipts(self):
        source = self.fixture('classic-anchors.png')
        terrain = QImage(source.size(), QImage.Format.Format_RGB32)
        terrain.fill(QColor(51, 51, 51))
        painter = QPainter(terrain)
        for x in range(504, 578, 5):
            painter.fillRect(x, 0, 2, terrain.height(), QColor(136, 136, 136))
        painter.end()

        # The rails join all rows in the ordinary contrast mask. Build the
        # receipts from the existing synthetic glyphs, with both ink colors.
        mixed = terrain.copy()
        border = QColor(0, 0, 0)
        white_ink = QColor(184, 184, 184)
        exp_ink = QColor(202, 201, 44)
        for y in range(source.height()):
            for x in range(source.width() - 14):
                value = source.pixelColor(x, y).red()
                if value == 0:
                    mixed.setPixelColor(x + 14, y, border)
                elif value == 238:
                    mixed.setPixelColor(x + 14, y, exp_ink if y < 47 else white_ink)

        def padded(image, gutter):
            if not gutter:
                return image
            canvas = QImage(image.width() + gutter, image.height(), image.format())
            canvas.fill(QColor(16, 16, 16))
            painter = QPainter(canvas)
            painter.drawImage(0, 0, image)
            painter.end()
            return canvas

        for gutter in (0, 16):
            with self.subTest(right_gutter=gutter):
                blank, filled = padded(terrain, gutter), padded(mixed, gutter)
                results = self.read_images([blank, blank, *([filled] * 6), blank])
                self.assertEqual(results[0]['state'], 'empty')
                self.assertEqual(results[-1]['state'], 'empty')
                self.assertEqual([row['kind'] for row in results[-2]['lines']],
                                 ['exp', 'party_exp', 'item', 'meso'])
                tracker = PickupTracker()
                for index, result in enumerate(results):
                    tracker.ingest(result, index / 5)
                self.assertEqual(tracker.gain, 29)
                self.assertEqual(tracker.item_count, 1)
                self.assertEqual(tracker.last_item.name, 'Green Mushroom')

    def test_fading_and_line_movement_preserve_verified_name_and_visual_key(self):
        bright,faded=self.read_images([
            self.fixture('clear.png'),self.fixture('faded-moved.png'),
        ])
        self.assertEqual([row['mesos'] for row in faded['lines']],[29])
        self.assertEqual(bright['lines'][0]['visualKey'],faded['lines'][0]['visualKey'])
        self.assertEqual(faded['lines'][0]['rect']['y']-bright['lines'][0]['rect']['y'],20)

    def test_adjacent_receipts_can_share_one_narrow_contrast_band(self):
        source = self.fixture('classic-anchors.png')
        terrain = QImage(source.size(), QImage.Format.Format_RGB32)
        terrain.fill(QColor(17, 17, 17))
        painter = QPainter(terrain)
        painter.fillRect(597, 60, 2, 10, QColor(136, 136, 136))
        painter.end()
        mixed = terrain.copy()
        shades = {0: QColor(0, 0, 0), 238: QColor(184, 184, 184)}
        for top, bottom, offset in ((49, 65, 0), (67, 83, -4)):
            for y in range(top, bottom):
                for x in range(350, source.width() - 14):
                    color = shades.get(source.pixelColor(x, y).red())
                    if color is not None:
                        mixed.setPixelColor(x + 14, y + offset, color)

        results = self.read_images([terrain, *([mixed] * 5)])
        self.assertEqual([row['kind'] for row in results[-1]['lines']], ['item', 'meso'])
        tracker = PickupTracker()
        for index, result in enumerate(results):
            tracker.ingest(result, index / 5)
        self.assertEqual(tracker.item_count, 1)
        self.assertEqual(tracker.gain, 29)

    def test_bright_scenery_beside_log_cannot_hide_aligned_receipts(self):
        source = self.fixture('classic-anchors.png')
        terrain = QImage(640, source.height() + 64, QImage.Format.Format_RGB32)
        terrain.fill(QColor(17, 17, 17))
        painter = QPainter(terrain)
        for x in (622, 626, 630):
            painter.fillRect(x, 54, 1, 132, QColor(238, 238, 238))
        painter.end()

        # Bright palette edges outside the right-aligned popups can join
        # separate rows in both the ordinary and focused contrast masks.
        mixed = terrain.copy()
        shades = {0: QColor(0, 0, 0), 238: QColor(184, 184, 184)}
        for y in range(13, 84):
            for x in range(360, 581):
                color = shades.get(source.pixelColor(x, y).red())
                if color is not None:
                    mixed.setPixelColor(x + 37, y + 52, color)

        results = self.read_images([terrain, terrain, *([mixed] * 6), terrain, terrain])
        self.assertEqual(results[0]['state'], 'empty')
        self.assertEqual(results[-1]['state'], 'empty')
        tracker = PickupTracker()
        for index, result in enumerate(results):
            tracker.ingest(result, index / 5)
        self.assertEqual(tracker.gain, 29)
        self.assertEqual(tracker.item_count, 1)
        self.assertEqual(tracker.last_item.name, 'Green Mushroom')

    def test_faint_receipts_remain_readable_over_moving_scenery(self):
        source = self.fixture('classic-anchors.png')
        terrain = QImage(700, 244, QImage.Format.Format_RGB32)
        terrain.fill(QColor(62, 94, 73))
        painter = QPainter(terrain)
        colors = Random(591)
        for x in range(0, terrain.width(), 10):
            for y in range(0, terrain.height(), 4):
                green = colors.randrange(75, 211)
                painter.fillRect(x, y, 9, 4, QColor(green // 2, green, green // 2 + 12))
        painter.end()

        notices = QImage(640, terrain.height(), QImage.Format.Format_ARGB32)
        notices.fill(0)
        ink = {0: QColor(0, 0, 0, 160), 238: QColor(255, 255, 255, 154)}
        for y in range(13, 84):
            for x in range(360, 581):
                color = ink.get(source.pixelColor(x, y).red())
                if color is not None:
                    notices.setPixelColor(x + 55, y + 65, color)

        # The map scrolls past the right-aligned log and then reverses.
        images = []
        offsets = (0, 15, 30, 45, 60, 45, 30, 15, 0, 15, 30, 45, 60, 45, 30, 15, 0, 15)
        for index, offset in enumerate(offsets):
            frame = terrain.copy(offset, 0, 640, terrain.height())
            if 5 <= index < 16:
                painter = QPainter(frame)
                painter.drawImage(0, 0, notices)
                painter.end()
            images.append(frame)

        results = self.read_images(images)
        self.assertTrue(all(row['state'] == 'empty' for row in results[:5] + results[-2:]))
        tracker = PickupTracker()
        for index, result in enumerate(results):
            tracker.ingest(result, index / 5)
        self.assertEqual(tracker.gain, 29)
        self.assertEqual(tracker.item_count, 1)
        self.assertEqual(tracker.last_item.name, 'Green Mushroom')
        self.assertEqual(tracker.gaps, 0)

    def test_empty_and_unreadable_are_distinct_and_neither_adds_currency(self):
        blank,unknown=self.read_images([self.fixture('empty.png'),self.fixture('unreadable.png')])
        self.assertEqual(blank['state'],'empty');self.assertFalse(blank['partial'])
        self.assertEqual(unknown['state'],'unreadable');self.assertTrue(unknown['partial'])
        self.assertEqual(blank['lines'],[])
        self.assertTrue(unknown['lines'])
        self.assertTrue(all(row['kind']=='unknown' and row['mesos'] is None and row['visualKey']
            for row in unknown['lines']))

    def test_budget_exhaustion_keeps_previously_verified_rows(self):
        # Uncached older rows can be deferred so newest arrivals get first OCR.
        # Each exact failed mask is cached; later frames finish older work while
        # retaining every visible row as non-currency continuity evidence.
        results=self.read_images([self.fixture('budget.png')]*18)
        result=results[-1]
        self.assertEqual([row['mesos'] for row in result['lines'] if row['mesos'] is not None],[29])
        self.assertEqual(result['state'],'readable');self.assertTrue(result['partial'])
        self.assertTrue(all(read['lines'] and read['partial'] for read in results))
        self.assertEqual(len(results[0]['lines']),len(result['lines']))

    def test_chat_prefix_and_invalid_amounts_never_become_currency(self):
        names=['chat-prefix.png','abbreviated-amount.png','invalid-grouping.png','negative-amount.png']
        for name,result in zip(names,self.read_images([self.fixture(name) for name in names])):
            self.assertFalse(any(row['mesos'] is not None for row in result['lines']),name)
