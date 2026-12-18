"""Generated public native-frame fixtures exercise the reader's primary role.

No screenshots, game access, markets or live capture are needed. The frame/tab/
slot layout matches the generated Rust association fixtures; titles use the
bundled public UI font rather than private recordings.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from PySide6.QtCore import QRect,Qt
from PySide6.QtGui import QColor,QFont,QFontDatabase,QImage,QPainter
from PySide6.QtWidgets import QApplication

from price_lens.platform_paths import reader_binary

ROOT=Path(__file__).resolve().parents[1]
BINARY=reader_binary(ROOT)


@unittest.skipUnless(BINARY.is_file(),'Build the screen reader first')
class InventoryTooltipReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        font_id=QFontDatabase.addApplicationFont(str(ROOT/'price_lens/resources/fonts/InterVariable.ttf'))
        cls.font=QFont(QFontDatabase.applicationFontFamilies(font_id)[0]);cls.font.setPixelSize(14)

    def frame(self,*,marker=True,header=True,title=True,comparison=True,primary=True,shop=False,
              tab=0,primary_name='Emerald Staff',single_name='Mithril Pole Arm',
              primary_rect=(1024,180,236,270),comparison_rect=(1263,180,236,240)):
        image=QImage(1500,900,QImage.Format.Format_RGBA8888);image.fill(QColor(20,35,20))
        painter=QPainter(image);painter.setFont(self.font)
        ix,iy=1293,90
        painter.fillRect(ix,iy,207,285,QColor(245,246,247))
        painter.fillRect(ix+4,iy+2,199,17,QColor('white'))
        for x in range(ix+8,ix+128,6):painter.fillRect(x,iy+7,2,6,QColor('black'))
        for cx,color in [(168,(220,85,68)),(181,(220,85,68)),(194,(51,153,204))]:
            painter.fillRect(ix+cx-4,iy+5,8,10,QColor(*color))
        for index in range(6):
            painter.fillRect(ix+6+33*index,iy+23,29,17,
                QColor(234,101,129) if index==tab else QColor(180,180,180))
        if not header:painter.fillRect(ix+4,iy+21,33,21,QColor(40,40,70))
        for (x,y,width,height),name,visible,is_primary in [
            (primary_rect,primary_name,primary,True),
            (comparison_rect,single_name,comparison,False)]:
            if not visible:continue
            painter.fillRect(x,y,width,height,QColor(30,30,70))
            painter.fillRect(x+1,y,1,height,QColor(190,190,205))
            painter.fillRect(x+width-2,y,1,height,QColor(190,190,205))
            painter.fillRect(x,y+1,width,1,QColor(190,190,205))
            if marker or not is_primary:
                for dy in range(5):
                    for dx in range(5):
                        if abs(dx-2)+abs(dy-2)<=2:
                            painter.fillRect(x+9+dx,y+15+dy,1,1,QColor(85,204,255))
            if title or not is_primary:
                painter.setPen(QColor(240,240,240));painter.drawText(x+17,y+23,name)
        if shop:
            painter.drawImage(20,500,QImage(str(ROOT/'vendor/minerva/samples/player-shop/ideal-ratio-weapons-and-a-robe.png')))
        painter.end();return image

    def read(self,images,*,pointer=(1378,152),annotations=(),inventory_only=False,progressive=False,retry=True):
        if isinstance(images,QImage):images=[images]
        with tempfile.TemporaryDirectory(prefix='lupin-generated-inventory-') as directory:
            requests=[]
            for index,image in enumerate(images):
                path=Path(directory)/f'{index}.png';self.assertTrue(image.save(str(path)))
                requests.append(dict(path=str(path),at_ms=index,tooltip=True,
                    tooltip_retry=retry if isinstance(retry,bool) else retry[index],
                    inventory_only=inventory_only,progressive_tooltip=progressive,progressive_shop=progressive,
                    pointer=dict(zip(('x','y'),pointer)),
                    annotations=[dict(zip(('x','y','width','height'),rect.getRect())) for rect in annotations]))
            result=subprocess.run([str(BINARY)],input=''.join(json.dumps(r)+'\n' for r in requests),
                text=True,capture_output=True,check=True,timeout=30,
                env={**os.environ,'RAYON_NUM_THREADS':'2'})
        values=[json.loads(line) for line in result.stdout.splitlines()]
        if not progressive:self.assertEqual(len(values),len(images))
        else:self.assertGreaterEqual(len(values),len(images))
        self.assertTrue(all('error' not in value for value in values),values)
        return values

    def test_inventory_probe_keeps_primary_identity_and_only_one_partial_phase(self):
        values=self.read(self.frame(shop=True),inventory_only=True,progressive=True)
        self.assertEqual(len(values),2)
        self.assertTrue(values[0]['tooltipPartial']);self.assertTrue(values[0]['shopDeferred'])
        for value in values:
            self.assertEqual(value['tooltipAssociation']['state'],'inventory-primary')
            self.assertEqual(value['tooltip']['found']['name'],'Emerald Staff')
            self.assertFalse(value.get('shopPartial',False))
            self.assertFalse(value['inventoryProbe']['absent'])

    def test_independently_capped_pairs_allow_different_widths_and_fitted_bottoms(self):
        from price_lens.tooltip_association import TooltipAssociation
        layouts=(
            ((863,180,400,300),(1266,180,232,240)),
            ((863,180,236,300),(1102,180,397,240)),
            ((1024,280,236,200),(1263,180,236,300)),
            ((1024,180,236,300),(1263,280,236,200)),
            ((863,280,400,200),(1266,180,232,300)),
        )
        for primary,comparison in layouts:
            for shop in (False,True):
                with self.subTest(primary=primary,comparison=comparison,shop=shop):
                    image=self.frame(primary_rect=primary,comparison_rect=comparison,shop=shop)
                    result=self.read(image,inventory_only=shop,retry=False)[0]
                    self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                    self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
                    self.assertEqual(result['tooltipAssociation']['panel']['width'],primary[2])
                    self.assertEqual(result['tooltipAssociation']['panel']['y'],primary[1])
                    proof=TooltipAssociation.from_result(result,image,pointer=(1378,152))
                    self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,(1378,152)))

    def test_right_edge_inventory_description_uses_the_visible_native_rim(self):
        from price_lens.tooltip_association import TooltipAssociation
        name = 'One-Handed Axe Attack Scroll: Intermediate'
        pointer = (1378, 152)
        cases = (
            (self.frame(primary=False, comparison_rect=(901,180,600,250), tab=1,
                        single_name=name), 'single', name, [1]),
            (self.frame(primary_rect=(1026,180,236,270), comparison_rect=(1265,180,236,240)),
             'primary-left', 'Emerald Staff', [0,1]),
        )
        for image,layout,title,trims in cases:
            with self.subTest(layout=layout):
                result=self.read(image,inventory_only=True,retry=False)[0]
                association=result['tooltipAssociation']
                self.assertEqual(association['layout'],layout)
                self.assertEqual(association['frameRightTrims'],trims)
                self.assertEqual(result['tooltip']['found']['name'],title)
                proof=TooltipAssociation.from_result(result,image,pointer)
                self.assertIsNotNone(proof)
                self.assertTrue(proof.matches(image,pointer))

                # Full-display capture still verifies the game's actual crop.
                # Incidental pixels on the desktop cannot supply the outer rim.
                display=QImage(1580,900,image.format());display.fill(QColor('white'))
                painter=QPainter(display);painter.drawImage(0,0,image);painter.end()
                self.assertIsNone(TooltipAssociation.from_result(result,display,pointer))
                on_display={**result,'gameArea':dict(x=0,y=0,width=1500,height=900)}
                self.assertIsNotNone(TooltipAssociation.from_result(on_display,display,pointer))

                # A rim masked by the app's own label remains unknown.
                box=proof.comparison if proof.comparison is not None else proof.panel
                right=QRect(box.right(),box.y()+18,1,box.height()-28)
                self.assertFalse(proof.matches(image,pointer,exclude=(right,)))

    def test_right_edge_without_a_visible_middle_stroke_cannot_price_a_comparison(self):
        for right in (1502,1503):
            with self.subTest(right=right):
                image=self.frame(primary_rect=(right-475,180,236,270),
                                 comparison_rect=(right-236,180,236,240))
                result=self.read(image,inventory_only=True,retry=False)[0]
                self.assertEqual(result['tooltip'],'none')
                self.assertNotEqual(result['tooltipAssociation']['state'],'inventory-primary')

    def test_arbitrary_vertical_offsets_and_incomplete_wide_pairs_remain_unbound(self):
        for offset in (8,30):
            with self.subTest(offset=offset):
                image=self.frame(comparison_rect=(1263,180+offset,236,210))
                result=self.read(image)[0]
                self.assertEqual(result['tooltipAssociation']['state'],'rejected')
                self.assertEqual(result['tooltip'],'none')
        image=self.frame(primary_rect=(863,180,400,300),comparison_rect=(1266,180,232,240))
        painter=QPainter(image);painter.fillRect(863,180,400,3,QColor(30,30,70));painter.end()
        result=self.read(image)[0]
        self.assertEqual(result['tooltipAssociation']['state'],'rejected')
        self.assertEqual(result['tooltip'],'none')

    def test_wide_scroll_reads_the_complete_current_header_before_caching(self):
        # The first marker read stops at this gap. Price the complete current
        # title in the same request, including when a shop is open.
        image=self.frame(primary=False,comparison_rect=(899,180,600,250),tab=1,
                         single_name='One-Handed Axe Attack Scroll:    Intermediate')
        first,cached=self.read([image,image],retry=False,inventory_only=True)
        for result in (first,cached):
            self.assertEqual(result['tooltipAssociation']['layout'],'single')
            self.assertEqual(result['tooltip']['found']['name'],'One-Handed Axe Attack Scroll: Intermediate')
        self.assertFalse(first['tooltipCacheHit'])
        self.assertTrue(cached['tooltipCacheHit'])

    def test_wide_native_panes_use_the_frame_near_the_cell_and_not_the_closest_title(self):
        from price_lens.tooltip_association import TooltipAssociation
        scroll='One-Handed Axe Attack Scroll: Intermediate'
        cases=(
            (self.frame(primary=False,tab=1,shop=True,comparison_rect=(675,180,824,250),
                        single_name='One-Handed Axe Attack Scroll:    Intermediate'),2,scroll,'single'),
            (self.frame(primary_rect=(466,180,824,270),comparison_rect=(1293,180,206,240),
                        shop=True),1,'Emerald Staff','primary-left'),
            # A separately framed popup far from the cell does not become an
            # inventory comparison just because it enters the wider search.
            (self.frame(primary_rect=(270,205,236,220),shop=True),1,'Mithril Pole Arm','single'),
        )
        for frame,scale,name,layout in cases:
            with self.subTest(scale=scale,name=name):
                image=frame.scaled(frame.width()*scale,frame.height()*scale,
                    Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
                pointer=(1378*scale,152*scale)
                first,steady=self.read([image,image],pointer=pointer,inventory_only=True,retry=False)
                for result in (first,steady):
                    self.assertEqual(result['tooltipAssociation']['layout'],layout)
                    self.assertEqual(result['tooltip']['found']['name'],name)
                    proof=TooltipAssociation.from_result(result,image,pointer)
                    self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,pointer))
                self.assertTrue(steady['tooltipCacheHit'])

    def test_hidden_selected_tab_cannot_make_the_equipped_member_of_a_wide_pair_priceable(self):
        frame=self.frame(primary_rect=(466,180,824,270),comparison_rect=(1293,180,206,240),tab=1)
        painter=QPainter(frame);painter.fillRect(1332,113,29,17,QColor('white'));painter.end()
        rejected=self.read(frame,retry=False)[0]
        self.assertEqual(rejected['tooltipAssociation']['state'],'rejected')
        self.assertEqual(rejected['tooltip'],'none')

    def test_wide_scrolls_bind_without_retry_on_use_tab_at_multiple_scales(self):
        from price_lens.tooltip_association import TooltipAssociation
        for scale in (1,1.25,2):
            for name in ('One-Handed Axe Attack Scroll: Intermediate','Bottomwear HP Scroll: Greater'):
                with self.subTest(scale=scale,name=name):
                    image=self.frame(primary=False,comparison_rect=(899,180,600,250),tab=1,single_name=name,shop=True)
                    image=image.scaled(round(image.width()*scale),round(image.height()*scale),
                        Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.FastTransformation)
                    pointer=(round(1378*scale),round(152*scale))
                    result=self.read(image,pointer=pointer,retry=False,inventory_only=True)[0]
                    self.assertEqual(result['tooltipAssociation']['layout'],'single')
                    self.assertEqual(result['tooltip']['found']['name'],name)
                    proof=TooltipAssociation.from_result(result,image,pointer=pointer)
                    self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,pointer))

    def test_shop_probe_cannot_promote_an_unbound_description_to_inventory(self):
        result=self.read(self.frame(primary=False,shop=True),pointer=(1250,150),inventory_only=True)[0]
        self.assertEqual(result['tooltip'],'none')
        self.assertTrue(result['inventoryProbe']['absent'])
        self.assertIsNotNone(result['shop'])

    def test_delayed_description_does_not_become_a_permanent_negative_source(self):
        before,after=self.read([self.frame(primary=False,comparison=False),self.frame()],inventory_only=True)
        self.assertEqual(before['tooltip'],'none');self.assertFalse(before['inventoryProbe']['absent'])
        self.assertEqual(after['tooltip']['found']['name'],'Emerald Staff')

    def test_cold_primary_marker_loss_reads_current_primary_letters_with_and_without_shop(self):
        for shop in (False,True):
            with self.subTest(shop=shop):
                result=self.read(self.frame(marker=False,shop=shop))[0]
                self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
                self.assertLess(result['tooltip']['found']['area']['x'],1263)
                if shop:self.assertIsNotNone(result['shop'])

    def test_cold_obscured_source_header_never_prices_the_equipped_comparison(self):
        for marker in (False,True):
            with self.subTest(marker=marker):
                result=self.read(self.frame(header=False,marker=marker))[0]
                self.assertEqual(result['tooltipAssociation']['state'],'rejected')
                self.assertEqual(result['tooltip'],'none')

    def test_partly_hidden_primary_marker_does_not_change_the_item_role(self):
        for covered in (1,2,4):
            with self.subTest(covered=covered):
                image=self.frame();painter=QPainter(image)
                painter.fillRect(1033,195,covered,5,QColor(30,30,70));painter.end()
                result=self.read(image)[0]
                self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')

    def test_marker_and_cap_loss_keeps_ambiguous_bodies_out_of_generic_ocr(self):
        image=self.frame(marker=False);painter=QPainter(image)
        for x in (1024,1263):painter.fillRect(x,180,236,3,QColor(30,30,70))
        painter.end();result=self.read(image)[0]
        self.assertEqual(result['tooltipAssociation']['state'],'rejected')
        self.assertEqual(result['tooltip'],'none')

    def test_marker_and_primary_title_loss_never_borrows_a_previous_name(self):
        before,after=self.read([self.frame(),self.frame(marker=False,title=False)])
        self.assertEqual(before['tooltip']['found']['name'],'Emerald Staff')
        self.assertEqual(after['tooltip'],'none')

    def test_a_genuine_single_equipped_item_remains_readable_with_a_shop_open(self):
        result=self.read(self.frame(primary=False,shop=True),pointer=(1250,150))[0]
        self.assertEqual(result['tooltipAssociation']['state'],'normal')
        self.assertEqual(result['tooltip']['found']['name'],'Mithril Pole Arm')
        self.assertIsNotNone(result['shop'])

    def test_a_single_remote_linked_item_keeps_its_existing_pixel_only_path(self):
        result=self.read(self.frame(comparison=False,shop=True),pointer=(20,50))[0]
        self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
        self.assertTrue(result['tooltip']['found'].get('pinned'))

    def test_interior_rails_do_not_truncate_the_primary_or_comparison(self):
        image=self.frame(shop=True);p=QPainter(image)
        for x in (1194,1423):
            p.fillRect(x,184,3,224,QColor(45,45,80))
            p.fillRect(x+1,184,1,224,QColor(95,95,130))
        p.end();result=self.read(image)[0]
        self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
        self.assertEqual(result['tooltipAssociation']['panel']['width'],236)
        self.assertEqual(result['tooltipAssociation']['comparison']['width'],236)
        from price_lens.tooltip_association import TooltipAssociation
        proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],image,pointer=(1378,152))
        self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,(1378,152)))

    def test_contiguous_shop_labels_leave_enough_current_rail_above_and_below(self):
        from price_lens.tooltip_association import TooltipAssociation
        # Four stacked labels hide the middle of the left rail. The actual
        # name and cap stay exposed. A covered or broken rail still fails.
        image=self.frame(primary=False,comparison_rect=(1263,180,236,205),
                         shop=True,single_name='Axe Pole Arm')
        masks=[QRect(1036,209+i*40,234,40) for i in range(4)]
        painter=QPainter(image)
        for mask in masks:painter.fillRect(mask,QColor('#171c26'))
        painter.end()
        result=self.read(image,inventory_only=True,retry=False,annotations=masks)[0]
        self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
        found=result['tooltip']['found']
        self.assertEqual(found['name'],'Axe Pole Arm')
        proof=TooltipAssociation.read(result['tooltipAssociation'],found,image,
                                      pointer=(1378,152),exclude=masks)
        self.assertIsNotNone(proof)
        self.assertTrue(proof.matches(image,(1378,152),exclude=masks))
        for cover in (QRect(1263,180,3,205),QRect(1263,180,3,200)):
            blocked=[*masks,cover]
            self.assertFalse(proof.matches(image,(1378,152),exclude=blocked))
            self.assertEqual(self.read(image,inventory_only=True,retry=False,annotations=blocked)[0]['tooltip'],'none')
        changed=image.copy()
        painter=QPainter(changed);painter.fillRect(1263,188,3,21,QColor('#171c26'));painter.end()
        self.assertFalse(proof.matches(changed,(1378,152),exclude=masks))

    def test_masked_rail_stops_at_a_verified_bottom_above_a_scenery_edge(self):
        from price_lens.tooltip_association import TooltipAssociation
        image=self.frame(primary=False,comparison_rect=(1263,180,236,205),
                         shop=True,single_name='Axe Pole Arm')
        masks=[QRect(1036,209+i*40,234,40) for i in range(4)]
        p=QPainter(image)
        for mask in masks:p.fillRect(mask,QColor('#171c26'))
        # One vertical contrast edge continues behind the window.
        p.fillRect(1496,385,3,100,QColor(30,30,70))
        p.fillRect(1497,385,1,100,QColor(190,190,205))
        p.end()
        closed=image.copy()
        p=QPainter(closed)
        p.fillRect(1263,384,236,3,QColor(30,30,70))
        p.fillRect(1263,385,236,1,QColor(190,190,205))
        p.end()
        open_end,complete=self.read([image,closed],inventory_only=True,retry=False,annotations=masks)
        self.assertEqual(open_end['tooltip'],'none')
        self.assertEqual(complete['tooltip']['found']['name'],'Axe Pole Arm')
        self.assertEqual(complete['tooltipAssociation']['panel']['height'],207)
        proof=TooltipAssociation.read(complete['tooltipAssociation'],complete['tooltip']['found'],
                                      closed,pointer=(1378,152),exclude=masks)
        self.assertIsNotNone(proof)
        self.assertTrue(proof.matches(closed,(1378,152),exclude=masks))

    def test_owned_labels_do_not_erase_the_native_border_or_supply_an_item_title(self):
        from PySide6.QtCore import QRect
        from price_lens.tooltip_association import TooltipAssociation
        image=self.frame(shop=True)
        hidden=[QRect(1012,y,36,35) for y in (225,270,315,360,405)]
        p=QPainter(image)
        for rect in hidden:p.fillRect(rect,QColor('#171c26'))
        p.end();result=self.read(image,annotations=hidden)[0]
        self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
        self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
        proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],image,exclude=hidden)
        self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,(1378,152),exclude=hidden))
        # Cover the native title with our own readable item name. The text may
        # not be promoted into this inventory cell's identity by OCR.
        title=QRect(1040,188,210,30);hidden.append(title);p=QPainter(image)
        p.fillRect(title,QColor('#171c26'));p.setFont(self.font);p.setPen(QColor('white'))
        p.drawText(1041,203,'Mithril Pole Arm');p.end()
        result=self.read(image,annotations=hidden)[0]
        self.assertFalse(isinstance(result['tooltip'],dict) and result['tooltip'].get('found',{}).get('name')=='Mithril Pole Arm')

    def test_new_item_tab_and_gold_rim_keep_the_same_independently_bound_primary(self):
        from price_lens.tooltip_association import TooltipAssociation
        image=self.frame();p=QPainter(image)
        for x,y,w,h in ((1372,137,32,1),(1372,168,32,1),(1372,137,1,32),(1403,137,1,32)):
            p.fillRect(x,y,w,h,QColor(255,153,0))
        p.end();after=image.copy();p=QPainter(after)
        p.setOpacity(.6);p.fillRect(1299,112,29,19,QColor('white'));p.setOpacity(1)
        for x,y,w,h in ((1372,137,32,1),(1372,168,32,1),(1372,137,1,32),(1403,137,1,32)):
            p.fillRect(x,y,w,h,QColor(255,221,0))
        p.end();results=self.read([image,after])
        for frame,result in zip((image,after),results):
            self.assertEqual(result['tooltipAssociation']['sourceTab'],0)
            proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],frame,pointer=(1378,152))
            self.assertIsNotNone(proof);self.assertIsNotNone(proof.header)
            self.assertTrue(proof.matches(image,(1378,152)));self.assertTrue(proof.matches(after,(1378,152)))
            changed=after.copy();changed.setPixelColor(1375,139,QColor('red'))
            self.assertFalse(proof.matches(changed,(1378,152)))

    def test_bright_tab_and_blinking_rim_bind_cold_and_across_capture_phases(self):
        from price_lens.tooltip_association import TooltipAssociation
        self.font=QFont(self.font)
        for scale in (.75,1,1.25,1.5,2):
            with self.subTest(scale=scale):
                compact=scale<1
                self.font.setPixelSize(15 if compact else 14)
                image=self.frame(primary=False,tab=1,shop=True,single_name='Red Potion',
                                 comparison_rect=(1248 if compact else 1263,180,236,240))
                painter=QPainter(image);painter.fillRect(1372,137,32,1,QColor(245,246,247))
                painter.fillRect(1372,138,32,1,QColor(206,201,190))
                if compact:
                    # Keep both rails exposed after the fractional pixel blend.
                    painter.fillRect(1484,180,3,240,QColor(30,30,70))
                painter.end()
                bright=image.copy();painter=QPainter(bright)
                painter.setOpacity(.85);painter.fillRect(1332,113,29,17,QColor('white'))
                painter.setOpacity(.82);painter.fillRect(1431,113,29,17,QColor('white'))
                painter.setOpacity(1);painter.fillRect(1372,137,32,1,QColor(253,172,49))
                painter.fillRect(1372,138,32,1,QColor(255,204,0));painter.end()
                size=(round(image.width()*scale),round(image.height()*scale))
                plain,flash=(frame.scaled(*size,Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation) for frame in (image,bright))
                pointer=(round(1378*scale),round(152*scale))
                for captured in (plain,flash):
                    result=self.read(captured,pointer=pointer,inventory_only=True,retry=False)[0]
                    self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                    self.assertEqual(result['tooltipAssociation']['sourceTab'],1)
                    self.assertEqual(result['tooltip']['found']['name'],'Red Potion')
                    proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],captured,pointer=pointer)
                    self.assertIsNotNone(proof)
                    self.assertTrue(proof.matches(plain,pointer),proof.failure_reason(plain,pointer))
                    self.assertTrue(proof.matches(flash,pointer),proof.failure_reason(flash,pointer))

    def test_peak_tab_flash_and_faint_outline_keep_a_wide_consumable_bound(self):
        from price_lens.tooltip_association import TooltipAssociation
        font=QFont(self.font);font.setPixelSize(16)
        # Match the horizontal glyph spacing of the reference fixture.
        # Windows full hinting snaps advances before fractional downscaling.
        font.setHintingPreference(QFont.HintingPreference.PreferVerticalHinting)
        name='One-Handed Axe Attack Scroll: Intermediate'
        for scale in (.75,1,1.25,1.5,2):
            with self.subTest(scale=scale):
                right=1484 if scale<1 else 1499
                fixture=self.frame(primary=False,tab=1,shop=True,
                    comparison_rect=(right-824,180,824,250),single_name='')
                painter=QPainter(fixture);painter.setFont(font);painter.setPen(QColor(240,240,240))
                painter.drawText(right-824+17,203,name);painter.end()
                frames=[]
                for phase,outer,inner in (
                        (0,(245,246,247),(206,201,190)),
                        (.92,(246,241,227),(210,201,175)),
                        (.89,(246,237,210),(213,201,162))):
                    painted=fixture.copy();painter=QPainter(painted)
                    painter.setOpacity(phase);painter.fillRect(1332,113,29,17,QColor('white'))
                    painter.fillRect(1431,113,29,17,QColor('white'))
                    painter.setOpacity(1);painter.fillRect(1372,137,32,1,QColor(*outer))
                    painter.fillRect(1372,138,32,1,QColor(*inner));painter.end()
                    frames.append(painted.scaled(round(painted.width()*scale),round(painted.height()*scale),
                        Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation))
                pointer=(round(1378*scale),round(152*scale))
                # Start at peak white on a fresh native reader. Then retain
                # both independently exported proofs through the other phases.
                for captured,result in zip(frames[1:],self.read(frames[1:],pointer=pointer,
                        inventory_only=True,retry=False)):
                    self.assertEqual(result['tooltipAssociation']['sourceTab'],1)
                    self.assertEqual(result['tooltip']['found']['name'],name)
                    proof=TooltipAssociation.from_result(result,captured,pointer)
                    self.assertIsNotNone(proof)
                    for current in frames:
                        self.assertTrue(proof.matches(current,pointer),proof.failure_reason(current,pointer))
                self.assertFalse(proof.matches(frames[0],(pointer[0]+round(36*scale),pointer[1])))

    def test_owner_line_is_separate_from_the_primary_item_title(self):
        image=self.frame(shop=True);p=QPainter(image);p.setFont(self.font)
        p.fillRect(1028,184,228,54,QColor(30,30,70))
        p.setPen(QColor(225,180,50));p.drawText(1090,203,"Owner's")
        for y in range(5):
            for dx in range(5):
                if abs(dx-2)+abs(y-2)<=2:p.fillRect(1033+dx,221+y,1,1,QColor(85,204,255))
        p.setPen(QColor(240,240,240));p.drawText(1041,229,'Emerald Staff');p.end()
        result=self.read(image)[0]
        self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
        self.assertEqual(result['tooltipAssociation']['panel']['y'],180)
        self.assertGreaterEqual(result['tooltip']['found']['area']['y'],215)

    def crafted(self, *, paired=True, marker="clear", owner_left=1090, name="Emerald Staff"):
        frame=self.frame(primary=paired,shop=True)
        x=1024 if paired else 1263
        p=QPainter(frame);p.setFont(self.font)
        p.fillRect(x+4,184,228,57,QColor(30,30,70))
        p.setPen(QColor(225,180,50));p.drawText(x+owner_left-1024,203,"Owner's")
        if marker!="absent":
            for y in range(5):
                for dx in range(3 if marker=="partial" else 5):
                    if abs(dx-2)+abs(y-2)<=2:p.fillRect(x+9+dx,219+y,1,1,QColor(85,204,255))
        if marker=="warm":
            p.fillRect(x+4,219,3,5,QColor(100,55,80))
        p.setPen(QColor(240,240,240));p.drawText(x+17,227,name);p.end()
        return frame

    def test_crafted_primary_uses_its_own_marker_even_when_comparison_has_a_clearer_one(self):
        from price_lens.tooltip_association import TooltipAssociation
        for marker, owner_left in (("partial",1041),("partial",1090),("warm",1090),
                                   ("clear",1090),("absent",1117)):
            with self.subTest(marker=marker,owner_left=owner_left):
                image=self.crafted(marker=marker,owner_left=owner_left)
                result=self.read(image,inventory_only=True,retry=False)[0]
                self.assertEqual(result['tooltipAssociation']['layout'],'primary-left')
                self.assertIsInstance(result['tooltip'],dict)
                title=result['tooltip']['found']
                self.assertEqual(title['name'],'Emerald Staff')
                self.assertGreaterEqual(title['area']['y'],213)
                proof=TooltipAssociation.from_result(result,image,(1378,152))
                self.assertIsNotNone(proof)
                self.assertTrue(proof.matches(image,(1378,152)))

    def test_warm_transparency_beside_an_inventory_marker_needs_a_native_frame(self):
        from price_lens.tooltip_association import TooltipAssociation
        image=self.crafted(paired=False,marker="warm")
        result=self.read(image,inventory_only=True,retry=False)[0]
        self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
        self.assertEqual(result['tooltip']['found']['name'],'Emerald Staff')
        proof=TooltipAssociation.from_result(result,image,(1378,152))
        self.assertIsNotNone(proof)
        self.assertTrue(proof.matches(image,(1378,152)))
        broken=image.copy()
        p=QPainter(broken);p.fillRect(1263,180,236,3,QColor(30,30,70));p.end()
        self.assertEqual(self.read(broken,inventory_only=True,retry=False)[0]['tooltip'],'none')

    def test_unreadable_crafted_title_never_prices_owner_or_equipped_comparison(self):
        image=self.crafted(marker="partial",name="")
        self.assertEqual(self.read(image,inventory_only=True,retry=True)[0]['tooltip'],'none')

    def test_single_inventory_items_have_current_slot_and_frame_proofs(self):
        image=self.frame(primary=False,shop=True);result=self.read(image)[0]
        association=result['tooltipAssociation']
        self.assertEqual(association['state'],'inventory-primary')
        self.assertEqual(association['version'],3);self.assertEqual(association['layout'],'single')
        self.assertIsNone(association['comparison'])
        self.assertEqual(result['tooltip']['found']['name'],'Mithril Pole Arm')
        from price_lens.tooltip_association import TooltipAssociation
        proof=TooltipAssociation.read(association,result['tooltip']['found'],image,pointer=(1378,152))
        self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,(1378,152)))

    def test_single_items_bind_on_every_inventory_tab_with_or_without_a_shop(self):
        from price_lens.tooltip_association import TooltipAssociation
        for tab,name in enumerate(('Emerald Staff','Red Potion','Relaxer','Bronze Ore','Power Elixir','White Potion')):
            for shop in (False,True):
                with self.subTest(tab=tab,shop=shop):
                    image=self.frame(primary=False,tab=tab,single_name=name,shop=shop)
                    values=self.read(image,inventory_only=shop,progressive=True)
                    for result in values:
                        self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                        self.assertEqual(result['tooltipAssociation']['sourceTab'],tab)
                        self.assertEqual(result['tooltipAssociation']['layout'],'single')
                        self.assertEqual(result['tooltip']['found']['name'],name)
                        proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],image,pointer=(1378,152))
                        self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,(1378,152)))
                    if shop:
                        self.assertTrue(values[0]['tooltipPartial']);self.assertFalse(values[0]['inventoryProbe']['absent'])

    def test_newly_supported_tabs_still_require_current_inventory_controls(self):
        for tab in (1,2,3,5):
            with self.subTest(tab=tab):
                good=self.frame(primary=False,tab=tab,single_name='Red Potion',shop=True)
                bad=good.copy();painter=QPainter(bad)
                painter.fillRect(1293+190,95,8,10,QColor('#283749'));painter.end()
                before,after=self.read([good,bad],inventory_only=True)
                self.assertEqual(before['tooltipAssociation']['state'],'inventory-primary')
                self.assertNotEqual(after['tooltipAssociation']['state'],'inventory-primary')
                self.assertEqual(after['tooltip'],'none')

    def test_marker_title_cache_reuses_only_complete_current_ink_and_rebases_its_area(self):
        from PySide6.QtCore import QPoint,QRect
        original=self.frame(primary=False,tab=1,single_name='Red Potion')
        background=original.copy();p=QPainter(background)
        p.fillRect(1468,187,18,18,QColor(45,40,80));p.end()
        moved=original.copy();p=QPainter(moved);pane=QRect(1263,180,236,240)
        p.fillRect(pane,QColor('#142314'));p.drawImage(pane.topLeft()+QPoint(-2,3),original.copy(pane));p.end()
        other=self.frame(primary=False,tab=1,single_name='White Potion')
        bad=original.copy();p=QPainter(bad);p.fillRect(1483,95,8,10,QColor('#283749'));p.end()
        values=self.read([original,background,moved,other,original,bad],inventory_only=True)
        for index,name in enumerate(('Red Potion','Red Potion','Red Potion','White Potion','Red Potion')):
            self.assertEqual(values[index]['tooltip']['found']['name'],name)
        self.assertEqual([v.get('tooltipCacheHit',False) for v in values],[False,True,True,False,True,False])
        old=values[0]['tooltip']['found']['area'];new=values[2]['tooltip']['found']['area']
        self.assertEqual(new,{**old,'x':old['x']-2,'y':old['y']+3})
        self.assertEqual(values[-1]['tooltip'],'none')

    def test_scaled_native_pair_proofs_are_accepted_by_the_frontend(self):
        from price_lens.tooltip_association import TooltipAssociation
        original=self.frame()
        for scale in (1.25,1.5,2.0):
            with self.subTest(scale=scale):
                image=original.scaled(round(original.width()*scale),round(original.height()*scale),
                    Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
                pointer=(round(1378*scale),round(152*scale));result=self.read(image,pointer=pointer)[0]
                self.assertEqual(result['tooltipAssociation']['state'],'inventory-primary')
                self.assertIsInstance(result.get('tooltip'),dict)
                proof=TooltipAssociation.read(result['tooltipAssociation'],result['tooltip']['found'],image,pointer=pointer)
                self.assertIsNotNone(proof);self.assertTrue(proof.matches(image,pointer))


if __name__=='__main__':unittest.main()
