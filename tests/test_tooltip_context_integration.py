"""Native description proofs through the UI, with offline fixtures only."""
from copy import deepcopy
import time
from types import SimpleNamespace
import unittest

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor,QImage,QPainter

import test_ui_context as ui_fixtures


class TooltipContextIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ui_fixtures.ContextUiTests.setUpClass()

    def setUp(self):
        self.fixture=ui_fixtures.ContextUiTests(methodName='runTest')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.addCleanup(self.fixture.tearDown)
        self.window=self.fixture.window
        geometry=self.window.screens[self.window.screen_index].geometry()
        dpr=self.window.screens[self.window.screen_index].devicePixelRatio()
        self.size=(round(geometry.width()*dpr),round(geometry.height()*dpr))
        self.window.reader.shop_context=None
        self.window.reader.pointer=(340,190)
        self.window.reader.image=self.frame()
        self.window.reader.submitted_image=self.window.reader.image.copy()
        self.window.reader.game_area=self.window.reader.image.rect()

    def frame(self,point=(340,190),offset=(0,0)):
        image=QImage(*self.size,QImage.Format.Format_RGBA8888);image.fill(QColor('#24384b'))
        painter=QPainter(image)
        painter.fillRect(point[0]+offset[0],point[1]+offset[1],8,12,QColor('white'))
        painter.end();return image

    def reading(self):
        return {'atMs':int(time.monotonic()*1000),'shop':None,'hover':None,
                'pointerAtRead':[340,190],
                'tooltip':{'found':{'name':'Example Hat','area':dict(x=58,y=231,width=180,height=12)}},
                'tooltipAssociation':{'state':'inventory-primary','version':2,'token':'inventory:tab:slot',
                    'sourceKind':'inventory','layout':'primary-left',
                    'source':dict(x=300,y=150,width=230,height=300),
                    'slot':dict(x=324,y=174,width=36,height=36),
                    'panel':dict(x=50,y=220,width=240,height=330),
                    'comparison':dict(x=292,y=220,width=240,height=300),
                    'pointer':dict(x=340,y=190),'cursor':dict(x=334,y=184,width=32,height=36),
                    'guards':[dict(x=300,y=150,width=230,height=20),
                              dict(x=50,y=262,width=1,height=12),dict(x=287,y=262,width=1,height=12),
                              dict(x=292,y=262,width=1,height=12),dict(x=529,y=262,width=1,height=12)]}}

    def test_current_source_change_clears_primary_even_with_unchanged_description_pixels(self):
        w=self.window;w.on_reading(self.reading())
        self.assertIsNotNone(w.tooltip_context)
        changed=w.reader.image.copy();changed.setPixelColor(326,176,QColor('red'))
        w.reader.image=changed;w.on_image(changed)
        self.assertIsNone(w.tooltip_result);self.assertIsNone(w.tooltip_context)
        self.assertFalse(any(row.get('kind')=='item' for row in w.overlay.rows))

    def test_late_native_reply_checks_the_latest_source_before_showing_a_card(self):
        w=self.window;reply=self.reading()
        changed=w.reader.image.copy();changed.setPixelColor(326,176,QColor('red'))
        w.reader.image=changed
        w.on_reading(reply)
        self.assertIsNone(w.tooltip_result);self.assertIsNone(w.tooltip_context)

    def test_same_cell_cursor_motion_keeps_the_source_card_and_its_proofs(self):
        w=self.window;reply=self.reading();w.on_reading(reply)
        self.assertIsNotNone(w.tooltip_result)
        w.reader.image=self.frame((343,192));w.reader.pointer=(343,192)
        w.on_image(w.reader.image)
        self.assertEqual(w.tooltip_result['name'],'Example Hat')
        # A reply submitted before the small cursor motion remains valid only
        # because visible cell/name/frame evidence is still current.
        w.on_reading(reply)
        self.assertEqual(w.tooltip_context.token,'inventory:tab:slot')

    def test_one_pixel_slot_departure_invalidates_reader_reuse_and_keeps_the_gui_card(self):
        w=self.window
        reader=w.reader
        w.screens=[SimpleNamespace(geometry=reader.image.rect,devicePixelRatio=lambda:1)]
        w.on_reading(self.reading())
        proof=w.tooltip_context
        self.assertIsNotNone(proof)
        card=w.card_views[(True,1,0)]
        reader.tooltip_fingerprint=reader.fingerprint(reader.image,reader.tooltip_rect)
        edge=proof.slot.right()
        w.on_pointer(edge,190)
        self.assertIs(reader.tooltip_association,proof)
        self.assertTrue(proof.matches(reader.image,(edge,190)))

        w.on_pointer(edge+1,190)
        self.assertIsNone(w.tooltip_result)
        self.assertFalse(any(row.get('kind')=='item' for row in w.overlay.rows))
        w.on_pointer(edge,190)
        self.assertIsNone(reader.tooltip_association)
        self.assertIsNone(reader.tooltip_title_proof)
        self.assertIsNone(reader.tooltip_fingerprint)
        self.assertIsNone(reader.tooltip_rect)
        self.assertIs(w.card_views[(True,1,0)],card)

        reply=self.reading()
        reply['pointerAtRead']=[edge,190]
        reply['tooltipAssociation']['pointer']={'x':edge,'y':190}
        reply['tooltipAssociation']['cursor']['x']=edge-6
        w.on_reading(reply)
        self.assertEqual(w.tooltip_result['name'],'Example Hat')
        self.assertIs(w.card_views[(True,1,0)],card)
        self.assertTrue(any(row.get('kind')=='item' for row in w.overlay.rows))

    def test_manual_crop_keeps_proof_and_annotation_protection_in_their_coordinates(self):
        w=self.window;offset=(40,30)
        w.reader.crop=QRect(*offset,800,600)
        w.reader.image=self.frame(offset=offset);w.reader.submitted_image=w.reader.image.copy()
        w.reader.pointer=(340+offset[0],190+offset[1])
        reply=deepcopy(self.reading());reply['pointerAtRead']=list(w.reader.pointer)
        w.on_reading(reply)
        self.assertIsNotNone(w.tooltip_result)
        self.assertEqual(w.tooltip_context.slot,QRect(324,174,36,36))
        annotation=next(row for row in w.overlay.rows if row.get('kind')=='item')
        geometry=w.screens[w.screen_index].geometry()
        sx=geometry.width()/w.reader.image.width();sy=geometry.height()/w.reader.image.height()
        self.assertIn([round(340*sx),round(180*sy),round(230*sx),round(300*sy)],annotation['avoid_regions'])
        self.assertIn('bounds',annotation)


class InventoryTitleAdmissionTests(unittest.TestCase):
    """Native source, title, slot and cursor guards through the actual UI."""

    @classmethod
    def setUpClass(cls):
        from test_inventory_tooltip_reader import BINARY, InventoryTooltipReaderTests
        if not BINARY.is_file():
            raise unittest.SkipTest("Build the screen reader first")
        InventoryTooltipReaderTests.setUpClass()
        ui_fixtures.ContextUiTests.setUpClass()
        native = InventoryTooltipReaderTests()
        cls.point = (1378, 152)
        cls.image = native.frame(primary=False, single_name='Emerald Staff')
        cls.reply = native.read(cls.image, pointer=cls.point, retry=False)[0]

    def setUp(self):
        from price_lens.domain import Catalog
        from price_lens.reader_request import SubmittedRequest
        fixture = ui_fixtures.ContextUiTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.addCleanup(fixture.tearDown)
        w = self.window = fixture.window
        w.screens = [SimpleNamespace(geometry=self.image.rect, devicePixelRatio=lambda: 1)]
        w.screen_index = 0
        w.reader.pointer = self.point
        w.reader.image = w.reader.submitted_image = self.image
        w.reader.game_area = self.image.rect()
        w.reader.shop_context = None
        w.on_catalog(Catalog({'items': [dict(id=1000001, name='Emerald Staff')], 'scrolls': []}))
        self.assertEqual(self.reply['tooltipAssociation']['state'], 'inventory-primary')
        self.assertEqual(self.reply['tooltip']['found']['name'], 'Emerald Staff')
        self.read = {**self.reply, 'pointerAtRead': list(self.point),
                     '_submitted_request': SubmittedRequest('prices', self.image, self.point,
                                                              1, 1, time.monotonic())}
        self.title = QRect(*(self.reply['tooltip']['found']['area'][k] for k in ('x', 'y', 'width', 'height')))
        w.reader.tooltip_rect = self.title
        w.reader.tooltip_fingerprint = w.reader.fingerprint(self.image, self.title)

    def test_old_pointer_path_across_new_title_cannot_hide_inventory_price(self):
        w = self.window
        for x in range(1290, 1360, 21):
            w.observations.cursor_exclusions((x, 186))
        w.observations.cursor_exclusions(self.point)
        w.on_reading(self.read)
        self.assertIsNotNone(w.tooltip_context)
        self.assertEqual([r['name'] for r in w.overlay.rows if r['kind'] == 'item'], ['Emerald Staff'])
        self.assertTrue(w.observations.cursor_trail)  # Shop comparisons retain their history.

    def test_short_exact_inventory_title_requires_verified_ink_and_source(self):
        from price_lens.domain import Catalog
        from test_inventory_tooltip_reader import InventoryTooltipReaderTests
        w = self.window
        w.on_catalog(Catalog({'items': [dict(id=1000002, name='Zeco')]}))
        native = InventoryTooltipReaderTests()
        image = native.frame(primary=False, single_name='Zeco')
        w.reader.image = w.reader.submitted_image = image
        reply = deepcopy(self.reply)
        # The native fallback returns the glyph bounds without marker padding.
        reply['tooltip'] = {'found': dict(name='Zeco', area=dict(x=1280, y=191, width=32, height=13))}
        w.on_reading({**reply, 'tooltipAssociation': {'state': 'normal'}})
        self.assertIsNone(w.tooltip_result)
        w.on_reading(reply)
        self.assertIsNotNone(w.tooltip_context)
        self.assertEqual([r['name'] for r in w.overlay.rows if r['kind'] == 'item'], ['Zeco'])
        w.clear_tooltip()
        exact = w.catalog
        w.on_catalog(Catalog({'items': [dict(id=n, name='Zeco') for n in (1000002, 1000003)]}))
        w.on_reading(reply)
        self.assertIsNone(w.tooltip_result)
        w.on_catalog(exact)
        blank = image.copy()
        painter = QPainter(blank)
        painter.fillRect(1280, 191, 32, 13, QColor(30, 30, 70))
        painter.end()
        w.reader.image = w.reader.submitted_image = blank
        w.on_reading(reply)
        self.assertIsNone(w.tooltip_result)

    def test_current_cursor_can_still_block_a_real_title(self):
        w = self.window
        # Move the native title to the very top of the first slot's popup.
        # The hovered pointer remains in that slot, with its hand over the text.
        moved = self.image.copy()
        pane = QRect(1263, 180, 236, 240)
        painter = QPainter(moved)
        painter.drawImage(1263, 158, self.image.copy(pane))
        painter.fillRect(1266, 165, 230, 28, QColor(30, 30, 70))
        painter.fillRect(1374, 169, 28, 11, QColor('white'))
        painter.end()
        w.reader.image = w.reader.submitted_image = moved
        reply = deepcopy(self.reply)
        reply['tooltipAssociation']['panel']['y'] = 158
        reply['tooltip']['found']['area'] = dict(x=1362, y=169, width=64, height=13)
        w.on_reading(reply)
        self.assertIsNone(w.tooltip_result)
        w.reader.pointer = (1398, 152)
        reply['tooltipAssociation']['pointer']['x'] = w.reader.pointer[0]
        reply['tooltipAssociation']['cursor']['x'] = w.reader.pointer[0]-6
        w.on_reading(reply)
        self.assertIsNotNone(w.tooltip_result)

    def test_blocked_title_does_not_freeze_inventory_reuse_after_mask_leaves(self):
        w = self.window
        w.overlay.layout_boxes = [self.title.getRect()]
        w.on_reading(self.read)
        self.assertIsNone(w.tooltip_context)
        self.assertFalse(any(r['kind'] == 'item' for r in w.overlay.rows))
        self.assertIsNone(w.reader.tooltip_fingerprint)
        w.overlay.layout_boxes = []
        w.on_reading(self.read)
        self.assertIsNotNone(w.tooltip_context)
        self.assertEqual(w.tooltip_result['name'], 'Emerald Staff')


if __name__=='__main__':unittest.main()
