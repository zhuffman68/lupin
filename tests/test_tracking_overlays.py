"""Real overlay pixels must preserve the independently verified game HUD."""
import json,os,subprocess,tempfile,unittest
from pathlib import Path
from PySide6.QtCore import QRect,Qt,QPoint
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QApplication
from price_lens.annotations import AnnotationWindow
from price_lens.overlay_layout import PICKUP_HEIGHT, PICKUP_KEY, tracking_rows
from price_lens.platform_paths import reader_binary
import test_game_area as fixtures

ROOT=Path(__file__).resolve().parents[1]


def rows():
    return [dict(key='experience',kind='tracking',name='EXP · Character · Lv. 30',text='+1.20%',color='#e4bd7b',clock='01:20',
                 metrics=[('Gained','+1.20%'),('Per minute','+0.90%'),('Per hour','+54.0%')],footer='ETA 1h 20m',raw_hour='+54,000 EXP/hr',basis='',progress='24.10%',status=''),
            dict(key='meso-gain',kind='tracking',name='Meso gained',text='1,200',clock='01:20',color='#b7d4a9',
                 metrics=[('Picked up','+1,200'),('Per minute','+900'),('Per hour','+54,000')],footer='Last pickup: +29',status='Watching pickup messages')]


def pickup(total='24', name='Blue Potion', quantity='×1'):
    return dict(key=PICKUP_KEY, kind='pickup', name=name, text=total, quantity=quantity, receipt_id=['use', name])


class TrackingOverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_compact_cards_stack_with_independent_single_card_placement(self):
        window=AnnotationWindow(start_listener=False)
        try:
            for scale in (1,2):
                for supplied in (rows(),rows()[:1],rows()[1:]):
                    placed=tracking_rows(supplied,[120,90,1366,768],[QRect(405*scale,820*scale,36*scale,37*scale)],scale_x=1/scale,scale_y=1/scale)
                    window.read_command(json.dumps(dict(geometry=[0,0,1920,1080],rows=placed,reduce_motion=True)).encode())
                    boxes=[window.label_rect(row,QPoint()) for row in window.rows]
                    self.assertTrue(all(48<=box.height()<=60 and box.left()==124 for box in boxes))
                    self.assertTrue(all(box.right()<405 and box.width()<=273 for box in boxes))
                    self.assertLessEqual(max(box.bottom() for box in boxes)-min(box.top() for box in boxes)+1,122)
                    self.assertEqual(max(box.bottom() for box in boxes),853)
                    if len(boxes)==2:self.assertLess(boxes[0].bottom(),boxes[1].top())
                    self.assertTrue(all(not box.intersects(QRect(405,820,36,37)) for box in boxes))
        finally:window.close();window.deleteLater()

    def test_pickup_strip_preserves_both_tracking_card_positions_and_falls_back_to_total(self):
        window = AnnotationWindow(start_listener=False)
        try:
            bounds = [40, 60, 1280, 720]
            for lane in (160, 200, 243, 244, 276):
                guard = QRect(bounds[0] + lane + 12, 726, 36, 37)
                plain = tracking_rows(rows(), bounds, [guard])
                supplied = tracking_rows([pickup(), *rows()], bounds, [guard])
                self.assertEqual(supplied[1:], plain)
                self.assertEqual(supplied[0]['pickup_compact'], lane < 244)
                window.read_command(json.dumps(dict(geometry=[0, 0, 1400, 840], rows=supplied, reduce_motion=True)))
                strip, exp, meso = [window.label_rect(row, QPoint()) for row in window.rows]
                self.assertEqual(strip.height(), PICKUP_HEIGHT)
                self.assertEqual(strip.width(), 120 if lane < 244 else exp.width())
                self.assertEqual(strip.bottom() + 3, exp.top())
                self.assertEqual(exp.bottom() + 3, meso.top())
                self.assertFalse(strip.intersects(guard))
            self.assertEqual(tracking_rows([pickup(), *rows()], [40, 60, 320, 135])[0]['key'], 'experience')
        finally:
            window.close()
            window.deleteLater()

    def test_pickup_repeats_roll_numbers_and_interrupted_names_keep_the_current_fade(self):
        window = AnnotationWindow(start_listener=False)
        try:
            def send(row, reduced=False):
                supplied = tracking_rows([row], [0, 0, 800, 800], [QRect(288, 744, 36, 37)])
                window.read_command(json.dumps(dict(geometry=[0, 0, 800, 800], rows=supplied, reduce_motion=reduced)))
                return window.rows[0]

            row = send(pickup(), reduced=True)
            box = window.label_rect(row, QPoint())
            same = pickup('26', quantity='×2')
            self.assertIs(send(same), row)
            self.assertIsNone(row['_pickup_transition'])
            self.assertEqual(set(row['_roll_animations']), {'text', 'quantity'})
            total_roll = row['_roll_animations']['text']
            total_roll.setCurrentTime(50)
            send(same)
            self.assertIs(row['_roll_animations']['text'], total_roll)
            self.assertEqual(total_roll.currentTime(), 50)

            next_pickup = pickup('27', 'Red Potion')
            send(next_pickup)
            self.assertNotIn('quantity', row['_roll_animations'])
            crossfade = row['_pickup_transition']
            crossfade.setCurrentTime(80)
            layers = window.pickup_layers(row)
            self.assertEqual([(layer['name'], weight) for layer, weight in layers],
                             [('Blue Potion', .5), ('Red Potion', .5)])
            send({**next_pickup, 'item_icon': ''})
            self.assertIs(row['_pickup_transition'], crossfade)
            long_name = 'One-Handed Axe Attack Scroll: Intermediate'
            last = pickup('1,234', long_name, '×1,207')
            send(last)
            self.assertEqual(window.pickup_layers(row), layers)
            self.assertEqual(window.label_rect(row, QPoint()), box)
            row['_pickup_transition'].setCurrentTime(160)
            self.assertEqual(window.pickup_layers(row)[0][0]['name'], long_name)
            send(last, reduced=True)
            self.assertIsNone(row['_pickup_transition'])
            self.assertEqual(row['_roll_animations'], {})
            self.assertFalse(window.grab().isNull())
        finally:
            window.close()
            window.deleteLater()

    def test_reused_card_clears_optional_raw_total_and_rate_after_mode_changes(self):
        window=AnnotationWindow(start_listener=False)
        try:
            for mode in ('both','percent','raw'):
                row=rows()[0]
                if mode=='both':row['raw_gain']='+1,200 EXP'
                if mode=='raw':row.pop('raw_hour')
                placed=tracking_rows([row],[120,90,1366,768],[QRect(405,820,36,37)])
                window.read_command(json.dumps(dict(geometry=[0,0,1920,1080],rows=placed,reduce_motion=True)))
                card=window.rows[0]
                self.assertEqual(card['_rolls']['header'].text,row.get('raw_gain',''))
                self.assertEqual(card['_rolls']['raw_hour'].text,row.get('raw_hour',''))
                self.assertEqual(card['_rolls']['detail'].text,'ETA 1h 20m')
                self.assertEqual(card['_rolls']['context'].text,'01:20')
                self.assertLessEqual(card['_height'],60)
        finally:window.close();window.deleteLater()

    def test_large_totals_share_a_unit_column_without_overlap(self):
        window=AnnotationWindow(start_listener=False)
        try:
            for count in ('285','9,876,543,210','999,999,999,999,999'):
                supplied=rows();supplied[1]['metrics'][0]=('Picked up',count)
                placed=tracking_rows(supplied,[120,90,1366,768],[QRect(405,820,36,37)])
                window.read_command(json.dumps(dict(geometry=[0,0,1920,1080],rows=placed,reduce_motion=True)))
                columns=[window.tracking_columns(row,window.label_rect(row,QPoint())) for row in window.rows]
                self.assertEqual(columns[0]['gain'].left(),columns[1]['gain'].left())
                self.assertEqual(columns[0]['unit'].center().x(),columns[1]['unit'].center().x())
                for row,parts in zip(window.rows,columns):
                    self.assertLess(parts['gain'].right(),parts['unit'].left())
                    self.assertFalse(parts['unit'].intersects(parts['context']))
                    font,_=window.tracking_gain_style(window.label_rect(row,QPoint()))
                    self.assertGreaterEqual(parts['gain'].height(),font.pixelSize())
                    from PySide6.QtGui import QFontMetrics
                    metrics=QFontMetrics(font);roll=row['_rolls']['gain']
                    width=sum(metrics.horizontalAdvance('0') if key is not None else metrics.horizontalAdvance(char) for key,char in roll.columns)
                    self.assertLessEqual(width,parts['gain'].width())
                    self.assertTrue(window.label_rect(row,QPoint()).contains(parts['unit']))
                self.assertEqual(window.tracking_values(window.rows[1])['detail'],'Last pickup: +29')
                self.assertEqual(window.tracking_values(window.rows[0])['basis'],'')
                self.assertEqual(window.tracking_values(window.rows[0])['gain'],'+1.20')
            supplied=rows()[1];supplied['metrics'][0]=('Picked up','—')
            self.assertEqual(window.tracking_values(supplied)['unit'],'')
        finally:window.close();window.deleteLater()

    def test_headings_and_exp_footer_align_at_compact_widths(self):
        from PySide6.QtGui import QFontMetrics
        window=AnnotationWindow(start_listener=False)
        try:
            for width in (200,240,273):
                supplied=[dict(row,x=4,y=100,tracking_width=width,tracking_height=56) for row in rows()]
                window.read_command(json.dumps(dict(geometry=[0,0,800,800],rows=supplied,reduce_motion=True)))
                for row in window.rows:
                    box=window.label_rect(row,QPoint());columns=window.tracking_columns(row,box)
                    rate_left=box.left()+6
                    self.assertEqual(columns['heading'].left(),rate_left)
                    self.assertLess(columns['heading'].right(),columns['context'].left())
                    self.assertEqual(columns['gain'].top(),box.top()+14)
                    self.assertEqual(columns['unit'].top(),box.top()+14)
                    self.assertEqual(columns['context'].top(),box.top()+1)
                    self.assertEqual(columns['detail'].top(),box.top()+43)
                    if row['key']=='experience':
                        self.assertEqual(columns['detail'].right(),columns['unit'].right())
                        self.assertEqual(columns['raw_hour'].left(),rate_left)
                        self.assertLess(columns['raw_hour'].right(),columns['detail'].left())
                        width_needed=QFontMetrics(window.name_font).horizontalAdvance(row['raw_hour'])
                        self.assertGreaterEqual(columns['raw_hour'].width(),width_needed)
            row=rows()[0];row['compact_note']='Paused'
            self.assertEqual(window.tracking_values(row)['basis'],'Paused')
        finally:window.close();window.deleteLater()

    def test_real_painted_cards_no_longer_destroy_window_detection(self):
        binary=reader_binary(ROOT)
        if not binary.exists():self.skipTest('Build the reader first')
        for width,height,scale in ((1366,796,1.0),(960,600,1.0),(1400,850,1.5),(1760,960,2.0)):
            with self.subTest(width=width,scale=scale),tempfile.TemporaryDirectory() as folder:
                frame=fixtures.game_frame(x=70,y=55,width=width,height=height,scale=scale,desktop=(1920,1080))
                clean=Path(folder)/'clean.png';frame.save(str(clean))
                def read(paths):
                    text=''.join(json.dumps(dict(path=str(p),auto_game=True,locate_only=True))+'\n' for p in paths)
                    result=subprocess.run([str(binary)],input=text,text=True,capture_output=True,check=True,timeout=15)
                    return [json.loads(line) for line in result.stdout.splitlines()]
                initial=read([clean])[0];area=initial['gameArea'];self.assertIsNotNone(area)
                bounds=[area[k] for k in ('x','y','width','height')]
                guards=[QRect(*(g[k] for k in ('x','y','width','height'))) for g in initial['gameGuards']]
                old=[dict(row,x=74,y=900,anchor='bottom_left',bounds=bounds,left_offset=i*304,bottom_offset=0,tracking_width=296,tracking_height=132) for i,row in enumerate(rows())]
                new=tracking_rows([pickup(), *rows()],bounds,guards)
                paths=[]
                for name,supplied in (('old',old),('new',new)):
                    overlay=AnnotationWindow(start_listener=False)
                    overlay.read_command(json.dumps(dict(geometry=[0,0,1920,1080],rows=supplied,reduce_motion=True)).encode())
                    pixels=overlay.grab().toImage();image=frame.copy();painter=QPainter(image);painter.drawImage(0,0,pixels);painter.end()
                    path=Path(folder)/(name+'.png');image.save(str(path));paths.append(path)
                    if name=='new':
                        for row in overlay.rows:
                            box=overlay.label_rect(row,QPoint());self.assertTrue(all(not box.intersects(guard) for guard in guards))
                    overlay.close();overlay.deleteLater()
                readings=read([clean,paths[0],clean,*([paths[1]]*4)])
                self.assertIsNone(readings[1]['gameArea'],'Control: the old card must reproduce HUD occlusion')
                for result in readings[2:]:self.assertEqual(result['gameArea'],area)

    def test_narrow_corner_is_used_before_moving_above_the_hud(self):
        window=AnnotationWindow(start_listener=False)
        try:
            for lane in (200,220,236):
                bounds=[40,50,1280,720];guard=QRect(40+lane+12,730,36,37)
                placed=tracking_rows(rows(),bounds,[guard])
                window.read_command(json.dumps(dict(geometry=[0,0,1400,900],rows=placed,reduce_motion=True)))
                boxes=[window.label_rect(row,QPoint()) for row in window.rows]
                self.assertEqual(max(box.bottom() for box in boxes),765)
                self.assertTrue(all(box.width()==lane and box.right()<guard.left() for box in boxes))
                self.assertTrue(all(not box.intersects(guard) for box in boxes))
            guard=QRect(40+160+12,730,36,37);placed=tracking_rows(rows(),[40,50,1280,720],[guard])
            window.read_command(json.dumps(dict(geometry=[0,0,1400,900],rows=placed,reduce_motion=True)))
            chat_top=guard.top()-round(guard.height()*.8)
            self.assertTrue(all(window.label_rect(row,QPoint()).bottom()<chat_top for row in window.rows))
        finally:window.close();window.deleteLater()
