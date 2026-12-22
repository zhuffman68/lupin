"""Extra crops use the existing desktop source. No live screen or game input."""
import unittest

from price_lens.mesos import PickupTracker
from price_lens.pickup_cadence import PickupCadence, extra_due
from test_pickup_arrivals import line, loot, experience, unknown, packet
from test_pickup_continuity import ink


class CadenceTests(unittest.TestCase):
    def test_bursts_decay_and_stale_frames_do_not_wake_capture(self):
        c=PickupCadence()
        self.assertEqual(c.observe(packet(),1),15)
        self.assertEqual(c.observe(packet(experience(156)),1.1),30)
        self.assertEqual(c.observe(packet(ink(line(29),250)),1.2),60)
        self.assertEqual(c.observe(packet(ink(line(29),213)),1.3,backlog=2),15)
        self.assertEqual(c.observe(packet(ink(line(29),170)),1.6),15)
        self.assertEqual(c.observe(packet(ink(line(29),77)),2.2),30)
        self.assertEqual(c.observe(packet(unknown('scenery'),partial=True),4),15)
        self.assertEqual(c.observe(packet(line(55)),2),15)
        self.assertEqual(c.observe(packet(loot('Ore',2)),4.1),60)
        self.assertEqual(c.observe(packet(line(88)),4.2,age_ms=140),15)

    def test_ideal_sixty_hz_source_keeps_full_frame_rate_constant(self):
        for rate in (15,30,60):
            full=extra=0
            last=-1
            for n in range(60):
                if n%6==0:
                    full+=1
                elif extra_due(rate,(n%6)/60,n/60-last):
                    last=n/60
                    extra+=1
            self.assertEqual((full,full+extra),(10,rate))

    def test_very_fast_sources_cannot_overrun_the_extra_crop_budget(self):
        for hz in (120,144,240,360):
            for rate in (30,60):
                last=-1
                samples=0
                for n in range(1,hz//10+1):
                    if extra_due(rate,n/hz,n/hz-last):
                        samples+=1
                        last=n/hz
                self.assertLessEqual(samples,rate//10-1)
                self.assertGreater(samples,0)

    def test_sub_forty_ms_intermediate_frame_does_not_delay_confirmation(self):
        for tick in (1/30,1/60):
            t=PickupTracker()
            t.ingest(packet(),.5)
            for n in range(1+round(.06/tick)):
                t.ingest(packet(ink(line(51),245-4*n)),1+n*tick)
                self.assertEqual(t.gain,0 if round(1000*n*tick)<40 else 51)

    def test_prior_read_requires_the_specific_pending_unknown(self):
        for case in ('correct','stale','wrong','reused','seed','resume','different slot','different key'):
            with self.subTest(case=case):
                t=PickupTracker()
                if case!='seed':t.ingest(packet(),.5)
                t.ingest(packet(ink(unknown('shape'),234),partial=True),1)
                if case=='resume':
                    t.pause(True)
                    t.pause(False)
                prior=dict(atMs=1000,visualKey='shape',key='mesos:51',y=156)
                if case=='wrong':prior['visualKey']='other'
                if case=='different slot':prior['y']=142
                if case=='different key':prior['key']='mesos:52'
                current=packet(dict(ink(line(51),222),priorRead=prior))
                t.ingest(current,1 if case=='reused' else 1.35 if case=='stale' else 1.1)
                self.assertEqual(t.gain,51 if case=='correct' else 0)
                if case=='correct':
                    t.ingest(current,1.2)
                    self.assertEqual(t.gain,51)

    def test_rapid_repeated_drops_at_multiple_source_rates(self):
        # EXP and party messages are just anchors. The same
        # amount and same item can arrive twice on one screen refresh.
        for hz in (30,60,120):
            with self.subTest(hz=hz):
                t=PickupTracker()
                pacer=PickupCadence()
                batches={0:[],12:['exp','party'],20:[63,'ore'],25:[63,'ore'],31:[12,36,42],
                         37:['exp','party'],43:['arrows','ore',81]}
                stack=[]
                last=-1
                for i in range(hz*2):
                    tick=round(i*60/hz)
                    for key in sorted(tuple(batches)):
                        if key<=tick:
                            stack=(stack+[(token,i) for token in batches.pop(key)])[-6:]
                    now=i/hz
                    if i%(hz//10):
                        if not extra_due(pacer.rate,(i%(hz//10))/hz,now-last):
                            continue
                        last=now
                    rows=[]
                    for k,(name,start) in enumerate(stack):
                        y=156-14*(len(stack)-k-1)
                        if isinstance(name,int):
                            row=line(name,y)
                        elif name in ('exp','party'):
                            row=experience(y,party=name=='party')
                        elif name=='arrows':
                            row=loot('Arrows for Bows',25,y,category='use')
                        else:
                            row=loot('Ore',1,y)
                        rows.append(ink(row,max(70,255-round((i-start)*210/hz))))
                    sample=packet(*rows)
                    pacer.observe(sample,now)
                    t.ingest(sample,now)
                self.assertEqual(t.gain,297)
                self.assertEqual(t.item_count,28)

    def test_altered_readback_cannot_be_used_for_different_quantity(self):
        t=PickupTracker()
        t.ingest(packet(),0)
        t.ingest(packet(ink(unknown('shadow'),240),partial=True),.2)
        prior=dict(atMs=200,y=156,visualKey='shadow',key='item:etc:ore:3')
        t.ingest(packet(dict(ink(loot('Ore',8),210),priorRead=prior)),.3)
        self.assertEqual(t.item_count,0)
