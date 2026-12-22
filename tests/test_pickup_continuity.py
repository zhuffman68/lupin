"""Bounded log continuity during partial reads, fades and separate bursts."""
import unittest

from price_lens.mesos import PickupTracker
from test_pickup_arrivals import line, loot, experience, packet, unknown


def ink(row, contrast):
    return dict(row, rect=dict(row['rect'], height=11), inkContrast=contrast)


class PickupContinuityTests(unittest.TestCase):
    def setUp(self):
        self.tracker = PickupTracker()
        self.clock = 100

    def see(self, *rows, partial=False):
        self.clock += .15
        self.tracker.ingest(packet(*rows, partial=partial), self.clock)

    def test_opening_stack_after_opaque_scenery_needs_a_second_read(self):
        region=(3,5,0,557,255)
        clutter=dict(packet(unknown('background'),partial=True),nativeCapAbsent=True,
                     deferred=True,_sample_region=region)
        first=dict(packet(ink(loot('Ore',1,142),251),ink(line(30),250)),_sample_region=region)
        for changed, expected in ((False,(30,1)),(True,(0,0))):
            with self.subTest(changed=changed):
                self.tracker.reset()
                for at in (1,1.05,1.10):
                    self.tracker.ingest(clutter,at)
                current=dict(first,_sample_region=(3,5,1,557,255)) if changed else first
                self.tracker.ingest(current,1.15)
                self.assertEqual((self.tracker.gain,self.tracker.item_count),(0,0))
                self.tracker.ingest(current,1.25)
                self.assertEqual((self.tracker.gain,self.tracker.item_count),expected)

    def test_ambiguous_or_preexisting_first_receipt_cannot_become_income(self):
        region=(3,5,0,557,255)
        noise=dict(packet(unknown('background'),partial=True),nativeCapAbsent=True,_sample_region=region)
        for obstruction in ('seed','cap','gap','pause','dim'):
            with self.subTest(obstruction=obstruction):
                self.tracker.reset()
                current=dict(packet(ink(line(42),180 if obstruction=='dim' else 250)),_sample_region=region)
                if obstruction=='seed':
                    self.tracker.ingest(current,.9)
                self.tracker.ingest(noise,1.)
                self.tracker.ingest(dict(noise,nativeCapAbsent=obstruction!='cap'),1.1)
                if obstruction=='pause':
                    self.tracker.pause(True)
                    self.tracker.pause(False)
                at=1.5 if obstruction=='gap' else 1.2
                self.tracker.ingest(current,at)
                self.tracker.ingest(current,at+.1)
                self.assertEqual(self.tracker.gain,0)

    def test_tracker_keeps_pending_literal_between_shifted_receipts(self):
        # Two known arrivals scroll up while the one between them is unreadable.
        self.see()
        self.see(ink(line(14,128),241),ink(loot('Ore',1,142,visual='ore'),241),ink(line(28),251))
        self.see(ink(line(14,100),227),ink(unknown('ore',114),226),ink(line(28,128),236),
                 ink(line(40,142),242),ink(line(50),252),partial=True)
        self.assertEqual(self.tracker.item_count,0)
        self.see(ink(loot('Ore',1,86,visual='ore'),213),ink(line(28,100),223),ink(line(40,114),230),
                 ink(line(50,128),238),ink(line(60,142),246),ink(line(70),243))
        self.assertEqual(self.tracker.item_count,1)

    def test_fresh_pair_swapping_positions_is_distinct_after_a_fade(self):
        self.see(ink(loot('Ore',1,142),182),ink(line(63),168))
        self.see(ink(unknown('faint',114),129),ink(line(63,142),230),ink(loot('Ore',1),226),partial=True)
        self.see(ink(line(63,142),201),ink(loot('Ore',1),192))
        self.assertEqual((self.tracker.gain,self.tracker.item_count),(63,1))

    def test_a_stationary_fading_exp_pair_cannot_move_a_hidden_receipt(self):
        self.see(ink(experience(86),132),ink(experience(128),159),
                 ink(experience(142,party=True),144),ink(line(11),119))
        self.see(ink(experience(86),102),ink(experience(100,party=True),119),
                 ink(unknown('hidden',128),156),ink(unknown('low',142),50),partial=True)
        for light in (70,50):
            self.see(ink(experience(86),light),ink(experience(128),light),ink(line(11),light))
        self.assertEqual(self.tracker.gain,0)

    def test_reappearing_tail_does_not_repeat_a_seeded_or_counted_receipt(self):
        for receipt in (line(50), loot("Ligator Skin", 1), loot("Arrows for Bows", 25, category='use')):
            for seeded in (False, True):
                with self.subTest(receipt=receipt['key'], seeded=seeded):
                    self.tracker.reset()
                    if not seeded:
                        self.see()
                    self.see(line(30, 142), receipt)
                    self.see(line(30, 142), receipt)
                    expected = self.tracker.gain, self.tracker.item_count
                    self.see(line(30, 142))
                    self.see(line(30, 142), receipt)
                    self.see(line(30, 142), receipt)
                    self.assertEqual((self.tracker.gain, self.tracker.item_count), expected)

    def test_missing_bottom_preserves_its_first_literal_and_tracks_a_real_scroll(self):
        self.see()
        self.see(line(30, 142), line(50))
        self.see(line(30, 142))
        self.assertEqual(self.tracker.gain, 30)
        self.see(line(30, 128), line(50, 142), line(60))
        self.assertEqual(self.tracker.gain, 80)
        self.see(line(30, 128), line(50, 142), line(60))
        self.assertEqual(self.tracker.gain, 140)

    def test_same_position_under_stationary_anchor_cannot_change_quantity_or_amount(self):
        for before, wrong, expected in ((loot("Ligator Skin", 1), loot("Ligator Skin", 7), (0, 1)),
                                        (line(63), line(83), (63, 0))):
            with self.subTest(kind=before['kind']):
                self.tracker.reset()
                self.see()
                for record in (before, before, wrong, wrong, before, before):
                    self.see(experience(142), record)
                self.assertEqual((self.tracker.gain, self.tracker.item_count), expected)

    def test_single_dimming_amount_cannot_turn_into_another_pickup(self):
        self.see()
        for amount, contrast in ((63, 245), (63, 203), (83, 121), (83, 94), (63, 83)):
            self.see(ink(line(amount), contrast))
        self.assertEqual(self.tracker.gain, 63)
        self.see(ink(line(83), 248))
        self.see(ink(line(83), 218))
        self.assertEqual(self.tracker.gain, 146)

    def test_neighboring_digits_and_repeated_receipts_are_separate_when_scrolled(self):
        self.see()
        rows = []
        for i, value in enumerate([63, 83, 63, 63]):
            rows.append(value)
            self.see(*(ink(line(n, 156 - 14*(i-j)), 250-25*(i-j)) for j,n in enumerate(rows)))
        self.see(*(ink(line(n, 114+14*j), 150+25*j) for j,n in enumerate(rows)))
        self.assertEqual(self.tracker.gain, 272)

    def test_a_hidden_party_row_cannot_push_a_dimming_bottom_up_twice(self):
        self.see(ink(experience(128), 188), ink(experience(142, party=True), 184), ink(line(11), 197))
        self.see(ink(unknown('old', 86), 146), ink(experience(100, party=True), 143),
                 ink(unknown('ink', 114), 154), ink(experience(142, party=True), 98),
                 ink(unknown('dim'), 136), partial=True)
        for value in (121, 91, 71):
            self.see(ink(experience(86), value), ink(experience(128), value),
                     ink(unknown('lost', 142), value), ink(line(11, visual=f'ink{value}'), value),
                     partial=True)
        self.assertEqual(self.tracker.gain, 0)

    def test_party_awards_do_not_displace_the_pending_receipt_they_just_pushed_up(self):
        self.see(ink(experience(142), 116), ink(experience(156, party=True), 118))
        self.see(ink(unknown('dim', 128), 87), ink(line(34), 233), partial=True)
        self.see(ink(unknown('faded', 100), 74), ink(line(34, 128), 208),
                 ink(experience(142), 233), ink(experience(156, party=True), 227), partial=True)
        self.assertEqual(self.tracker.gain, 34)

    def test_two_equal_amounts_between_identical_items_when_prior_rows_disappear(self):
        skin = lambda y: loot('Ligator Skin', 1, y)
        self.see(ink(experience(114), 80), ink(skin(128), 151), ink(line(65, 142), 149),
                 ink(skin(156), 177))
        self.see(ink(unknown('faint', 142), 169), ink(skin(156), 247), partial=True)
        self.see(ink(skin(114), 233), ink(line(63, 128), 241), ink(line(63, 142), 249),
                 ink(skin(156), 248))
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))
        for light in (225, 205, 180):
            self.see(ink(line(65, 86), 117), ink(skin(100), 141), ink(skin(114), light-3),
                     ink(line(63, 128), light), ink(line(63, 142), light+8), ink(skin(156), light+9))
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (126, 2))

    def test_repeated_items_in_same_order_do_not_imply_motion(self):
        for light in (245, 229, 213):
            self.see(ink(loot('Ligator Skin', 1, 128), light-32),
                     ink(line(63, 142), light-16), ink(loot('Ligator Skin', 1), light))
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))

    def test_rebrightening_one_changed_slot_does_not_count_the_rest_of_the_stack(self):
        self.see(ink(experience(128), 137), ink(line(63, 142), 141), ink(line(11), 152))
        for light in (247, 232, 215):
            self.see(ink(experience(128), light), ink(line(83, 142), light), ink(line(11), light))
        self.assertEqual(self.tracker.gain, 0)

    def test_a_lost_bottom_does_not_shift_the_reference_for_a_fresh_burst(self):
        self.see(ink(experience(142),196),ink(experience(156,party=True),191))
        self.see(ink(experience(142),156))
        self.see(ink(unknown('fading',142),105),partial=True)
        for light in (251,225):
            self.see(ink(line(36,142),light),ink(loot('Ore',1),light))
        self.assertEqual((self.tracker.gain,self.tracker.item_count),(36,1))

    def test_pending_currency_keeps_the_scroll_vote_over_stale_exp(self):
        self.see(ink(experience(142),187),ink(experience(156,party=True),184))
        self.see(ink(unknown('fading',86),67),ink(line(12),251),partial=True)
        self.see(ink(experience(100),138),ink(experience(114,party=True),110),ink(line(12,128),225),
                 ink(experience(142),239),ink(experience(156,party=True),238))
        self.assertEqual(self.tracker.gain,12)

    def test_numeric_counters_separate_credited_and_one_read_pickups(self):
        from price_lens.reader_metrics import ReaderMetrics
        metrics = self.tracker.metrics = ReaderMetrics()
        self.see()
        self.see(line(33,142),loot('Ore',3))
        self.see(line(33,142),loot('Ore',3))
        self.see(line(33,128),loot('Ore',3,142),line(43))
        self.tracker.interrupt(lost=True)
        self.assertEqual(metrics.counts['pickup.meso_confirmed'],1)
        self.assertEqual(metrics.counts['pickup.item_confirmed'],1)
        self.assertEqual(metrics.counts['pickup.meso_retired'],1)
        self.assertEqual(metrics.counts['pickup.interruption'],1)

    def test_hidden_anchor_reveals_two_distinct_receipts_without_double_credit(self):
        self.see()
        self.see(ink(loot('Ore',1),245))
        self.see(ink(loot('Ore',1),229))
        self.see(ink(experience(142),245),ink(loot('Ore',1),245))
        self.assertEqual(self.tracker.item_count,1)
        for light in (229,213):
            self.see(ink(loot('Ore',1,128),light-32),ink(experience(142),light),ink(loot('Ore',1),light))
        self.assertEqual(self.tracker.item_count,2)

    def test_returning_stationary_item_without_shift_cannot_confirm_a_burst(self):
        self.see(ink(loot('Ore',1),229))
        for light in (245,229,210):
            self.see(ink(experience(142),light),ink(loot('Ore',1),light))
        self.assertEqual(self.tracker.item_count,0)

    def test_short_burst_gets_two_distinct_observations_at_twenty_hz(self):
        from price_lens.mesos import PickupTracker
        for interval,expected in ((.1,0),(.05,42)):
            t=PickupTracker()
            t.ingest(packet(),0)
            for k in range(1,9):
                at=interval*k
                t.ingest(packet(line(42)) if .04<=at<.19 else packet(),at)
            self.assertEqual(t.gain,expected)

    def test_dimming_bottom_survives_an_isolated_upper_remnant(self):
        self.see(ink(experience(128),180),ink(line(36),227))
        self.see(ink(line(36),196))
        self.see(ink(experience(128),137))
        self.see(ink(experience(128),108),ink(line(36),136))
        self.see(ink(line(36),105))
        self.assertEqual(self.tracker.gain,0)

    def test_equal_receipt_returning_above_a_slightly_dimmer_copy_is_not_a_scroll(self):
        self.see(ink(loot('Ore',1),195))
        for light in (191,184):
            self.see(ink(loot('Ore',1,128),light-37),ink(line(65,142),light-21),ink(loot('Ore',1),light))
        self.assertEqual((self.tracker.gain,self.tracker.item_count),(0,0))

    def test_pending_different_item_shifts_past_old_matching_drop_after_partial_frames(self):
        skin=lambda y: loot("Skin",1,y)
        self.see(ink(line(34,128),135),ink(skin(142),170),ink(line(34),192))
        self.see(ink(unknown("faded"),160),partial=True)
        self.see(ink(unknown("blur",142),132),ink(skin(156),244),partial=True)
        self.see(ink(unknown("older",142),104),ink(skin(156),219),partial=True)
        self.see(ink(skin(114),63),ink(line(34,128),88),ink(skin(142),194),ink(loot('Ore',1),255))
        self.see(ink(skin(142),168),ink(loot('Ore',1),231),partial=True)
        self.assertEqual((self.tracker.gain,self.tracker.item_count),(0,2))
