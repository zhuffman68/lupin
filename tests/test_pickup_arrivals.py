"""Structured pickup arrivals with fixed-bottom 14px log geometry; no screenshots."""
from copy import deepcopy
import math
import unittest

from price_lens.mesos import PickupTracker
from price_lens.domain import Catalog


def line(amount, y=156, *, visual=None):
    return dict(key=f'mesos:{amount}', mesos=amount, kind='meso',
                rect=dict(x=350, y=y, width=200, height=10),
                visualKey=visual or f'meso-pixels-{amount}')


def anchor(label, y=156, *, visual=None):
    return dict(key=f'item:{label}', mesos=None, kind='item',
                rect=dict(x=350, y=y, width=200, height=10),
                visualKey=visual or f'anchor-pixels-{label}')


def experience(y, *, party=False):
    kind = 'party_exp' if party else 'exp'
    return dict(anchor(kind, y), kind=kind, key=f'{kind}:12')


def unknown(visual, y=156):
    return dict(key=f'visual:{visual}', mesos=None, kind='unknown',
                rect=dict(x=350, y=y, width=200, height=10), visualKey=visual)


def loot(name, quantity, y=156, *, category='etc', visual=None):
    return dict(key=f'item:{category}:{name.casefold()}:{quantity}', mesos=None, kind='item',
                rect=dict(x=350, y=y, width=200, height=10),
                visualKey=visual or f'{name}:{quantity}',
                item=dict(name=name, category=category, quantity=quantity))


def packet(*rows, partial=False):
    readable = any(row.get('kind') != 'unknown' for row in rows)
    return dict(valid=True, state='readable' if readable else 'unreadable' if partial else 'empty',
                partial=partial, lines=list(rows))


class PickupArrivalTests(unittest.TestCase):
    def setUp(self):
        self.tracker = PickupTracker()
        self.tracker.reset(0)

    def sample(self, at, *rows, partial=False):
        self.tracker.tick(at)
        return self.tracker.ingest(packet(*rows, partial=partial), at)

    def test_same_amount_repeats_are_distinct_arrivals_when_a_shared_anchor_proves_scroll(self):
        self.sample(.2, anchor('baseline'))
        self.sample(.4, anchor('baseline', 142), line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.6, anchor('baseline', 128), line(29, 142), line(29))
        self.sample(.8, anchor('baseline', 114), line(29, 128), line(29, 142), line(29))
        self.sample(1, anchor('baseline', 114), line(29, 128), line(29, 142), line(29))
        self.assertEqual(self.tracker.gain, 87)
        self.assertEqual(self.tracker.last_pickup, 29)

    def test_partial_bottom_replacement_requires_two_literal_observations(self):
        self.sample(.2, line(10))  # Already present when tracking began.
        self.sample(.4, line(29), partial=True)
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.6, line(29), partial=True)
        self.assertEqual(self.tracker.gain, 29)
        self.assertEqual(self.tracker.last_pickup, 29)

    def test_partial_birth_proof_survives_until_a_later_clear_confirmation(self):
        self.sample(.2, line(10))
        self.sample(.4, line(29), partial=True)
        self.sample(1.6, unknown('meso-pixels-29'), partial=True)
        self.assertEqual(self.tracker.gain, 0)
        self.sample(1.8, line(29))
        self.assertEqual(self.tracker.gain, 29)

    def test_unreadable_replacement_can_be_promoted_by_a_clear_bottom_row(self):
        self.sample(.2, line(1000))
        self.sample(.4, unknown('meso-pixels-29'), partial=True)
        self.sample(.6, unknown('meso-pixels-29'), partial=True)
        self.sample(.8, line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(1, line(29))
        self.sample(1.2, line(29))
        self.assertEqual(self.tracker.gain, 29)

    def test_spelling_or_amount_change_in_the_same_pixels_cannot_create_an_arrival(self):
        self.sample(.2, line(29, visual='unchanged'))
        self.sample(.4, line(20, visual='unchanged'))
        self.sample(.6, line(20, visual='unchanged'))
        self.assertEqual(self.tracker.gain, 0)

    def test_confirmed_items_share_arrival_proof_and_keep_independent_counts(self):
        self.tracker.set_catalog(Catalog({'items': [
            {'id': 4000001, 'name': 'Green Mushroom Cap'},
            {'id': 2000103, 'name': 'Green Mushroom Drink'},
            {'id': 4000002, 'name': 'Bronze Ore'},
            {'id': 4000003, 'name': 'Bronze Ore Fragment'},
        ]}))
        self.sample(.2, loot('Bronze Ore', 10))  # Present before tracking.
        self.sample(.4, loot('Bronze Ore', 10, 142), loot('Green Mushroo...', 2))
        self.sample(.6, loot('Bronze Ore', 10, 128), loot('Green Mushroo...', 2, 142), loot('Green Mushroo...', 2))
        self.sample(.8, loot('Bronze Ore', 10, 128), loot('Green Mushroo...', 2, 142), loot('Green Mushroo...', 2))
        self.assertEqual(self.tracker.gain, 0)
        self.assertEqual(self.tracker.item_count, 4)
        self.assertEqual(self.tracker.items['etc', 'green mushroom cap'].quantity, 4)
        first = self.tracker.checkpoint()
        self.assertEqual(first['item_quantity'], 4)
        self.assertEqual(first['items_picked_up'], [{'name': 'Green Mushroom Cap', 'category': 'etc', 'quantity': 4}])
        self.assertIsNone(self.tracker.checkpoint()['items_picked_up'])
        self.assertEqual(self.tracker.item_count, 4)
        self.assertEqual(self.tracker.canonical_item(self.tracker.parse(packet(loot('Bronze Ore...', 1)))[0].item).name,
                         'Bronze Ore...')

    def test_item_quantities_need_agreement_and_legacy_anchors_remain_readable(self):
        self.sample(.2)
        self.sample(.4, loot('Bronze Ore', 9, visual='receipt'))
        self.sample(.6, loot('Bronze Ore', 3, visual='receipt'))
        self.assertEqual(self.tracker.item_count, 0)
        self.sample(.8, loot('Bronze Ore', 3, visual='receipt'))
        self.assertEqual(self.tracker.item_count, 3)
        self.sample(1, loot('Bronze Ore', 3, 142, visual='receipt'), anchor('legacy'))
        self.sample(1.2, loot('Bronze Ore', 3, 142, visual='receipt'), anchor('legacy'))
        self.assertEqual(self.tracker.item_count, 3)
        for invalid in (True, -3, '3', 2_147_483_648):
            self.assertIsNone(self.tracker.parse(packet(loot('Bronze Ore', invalid))))

    def test_unrecognized_bottom_does_not_authorize_a_whole_partial_replacement(self):
        self.sample(.2, line(10))
        self.sample(.4, line(29, 142), unknown('unclassified-bottom'), partial=True)
        self.sample(.6, line(29, 142), unknown('unclassified-bottom'), partial=True)
        self.assertEqual(self.tracker.gain, 0)

    def test_visual_only_match_retains_but_never_confirms_a_new_currency_amount(self):
        self.sample(.2)
        self.sample(.4, line(29), partial=True)
        self.sample(.6, unknown('meso-pixels-29'), partial=True)
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.8, line(29), partial=True)
        self.assertEqual(self.tracker.gain, 29)

    def test_deferred_amount_keeps_its_arrival_until_two_literal_readings(self):
        self.sample(.2, anchor('baseline'))
        for at in (.4, .6):
            self.sample(at, anchor('baseline', 142), unknown('meso-pixels-29'), partial=True)
        # Repeated visual-only evidence must not consume an unknown pickup as
        # a non-currency anchor, or act as a first literal amount confirmation.
        self.sample(.8, anchor('baseline', 142), line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(1, anchor('baseline', 142), line(29))
        self.assertEqual(self.tracker.gain, 29)
        self.sample(1.2, anchor('baseline', 142), line(29))
        self.assertEqual(self.tracker.gain, 29)

    def test_an_omitted_item_can_resolve_between_proven_new_burst_rows(self):
        old = loot('Squishy Liquid', 1)
        scrolled = loot('Squishy Liquid', 1, 128)
        late = loot('Blue Potion', 3, 142, category='use')
        self.sample(.2, old)
        self.sample(.4, scrolled, line(29), partial=True)
        self.sample(.6, scrolled, late, line(29))
        self.assertEqual(self.tracker.item_count, 0)
        self.sample(.8, scrolled, late, line(29))
        self.sample(1, scrolled, late, line(29))
        self.assertEqual(self.tracker.item_count, 3)
        self.assertEqual(self.tracker.gain, 29)
        self.assertEqual(self.tracker.last_item.name, 'Blue Potion')

    def test_interior_hole_in_nominally_complete_burst_keeps_scroll_proof(self):
        # A missed band leaves no OCR work to flag as partial. Keep the
        # uniquely matched former bottom until the middle receipt resolves.
        self.sample(.15, line(100))
        self.sample(.30, line(100, 128), line(20))
        self.sample(.45, line(100, 128), line(20))
        self.assertEqual(self.tracker.gain, 20)
        burst = (line(100, 128), line(50, 142), line(20))
        self.sample(.60, *burst)
        self.assertEqual(self.tracker.gain, 20)
        self.sample(.75, *burst)
        self.sample(.90, *burst)
        self.assertEqual(self.tracker.gain, 70)

    def test_missing_middle_band_preserves_an_earlier_unconfirmed_item(self):
        self.sample(.15, line(100))
        self.sample(.30, line(100, 142), loot('Blue Potion', 2, category='use'))
        self.sample(.45, line(100, 128), line(20))
        self.assertEqual(self.tracker.item_count, 0)
        self.sample(.60, line(100, 128), loot('Blue Potion', 2, 142, category='use'), line(20))
        self.assertEqual(self.tracker.item_count, 2)
        self.assertEqual(self.tracker.gain, 20)

    def test_a_hole_in_a_seeded_or_stationary_log_supplies_no_birth_proof(self):
        self.sample(.15, line(100, 128), line(20))
        for at in (.30, .45, .60):
            self.sample(at, line(100, 128), line(50, 142), line(20))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.75, line(100, 128), line(20))
        for at in (.90, 1.05):
            self.sample(at, line(100, 128), line(50, 142), line(20))
        self.assertEqual(self.tracker.gain, 0)

    def test_gapped_scroll_still_updates_the_stationary_quantity_guard(self):
        self.sample(.15, line(100))
        for at in (.30, .45):
            self.sample(at, line(100, 128), loot('Blue Potion', 1, category='use'))
        for at in (.60, .75):
            self.sample(at, loot('Blue Potion', 7, category='use'))
        self.assertEqual(self.tracker.item_count, 1)

    def test_repeated_exp_rows_cannot_hold_a_full_log_still_over_a_new_receipt(self):
        for party, receipt in ((False, line(50, 142)), (True, loot('Bronze Ore', 2, 142))):
            with self.subTest(party=party):
                self.tracker.reset(0)
                old = [experience(y, party=party and i % 2) for i, y in enumerate(range(86, 157, 14))]
                self.sample(.15, *old)
                # A two-row scroll recreates most old EXP slots. The outlines
                # can move vertically by one pixel with different glyphs.
                burst = (experience(87), *old[1:4], receipt, old[-1])
                self.sample(.30, *burst)
                self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))
                self.sample(.45, *burst)
                self.sample(.60, *burst)
                self.assertEqual((self.tracker.gain, self.tracker.item_count),
                                 (0, 2) if party else (50, 0))

    def test_repeated_exp_does_not_recredit_a_revealed_old_row_or_change_quantity(self):
        exp = [experience(y) for y in range(86, 157, 14)]
        self.sample(.15, *exp[:4], loot('Blue Potion', 1, 142, category='use'), exp[-1])
        for at in (.30, .45, .60):
            self.sample(at, *exp[:4], loot('Blue Potion', 7, 142, category='use'), exp[-1])
        self.assertEqual(self.tracker.item_count, 0)
        self.tracker.reset(0)
        self.sample(.15, *exp[:4], unknown('unknown', 142), exp[-1], partial=True)
        for at in (.30, .45, .60):
            self.sample(at, *exp[:4], line(50, 142), exp[-1])
        self.assertEqual(self.tracker.gain, 0)

    def test_fresh_pending_receipt_beats_stale_exp_pair_after_partial_read(self):
        awards = (experience(142), experience(156, party=True))
        self.sample(.15, *awards)
        self.sample(.30, unknown('fading-exp', 128), unknown('fading-party', 142),
                    line(34), partial=True)
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.45, line(34, 128), *awards)
        self.assertEqual(self.tracker.gain, 34)
        self.sample(.60, line(34, 128), *awards)
        self.assertEqual(self.tracker.gain, 34)

    def test_new_burst_after_only_a_top_row_survives_the_fade(self):
        def native(row, contrast):
            return dict(row, rect=dict(row["rect"], height=11), inkContrast=contrast)

        def fade():
            self.tracker.reset(0)
            self.sample(.15, experience(142), experience(156))
            self.sample(.30, native(unknown("one", 142), 107), native(unknown("two"), 106),
                        partial=True)
            self.sample(.45, native(loot("Ligator Skin", 1, 86), 94))
            self.sample(.60, native(unknown("fading", 86), 91), partial=True)

        fresh = [native(line(70, 128), 244), native(line(67, 142), 243),
                 native(loot("Ligator Skin", 1), 243)]
        fade()
        self.sample(.75, *fresh)
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))
        self.sample(.90, *fresh)
        self.sample(1.05, *fresh)
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (137, 1))

        for name, burst, at in (
                ("dim", [dict(row, inkContrast=120) for row in fresh], .75),
                ("expired", fresh, 1.95),
                ("missing", fresh[::2], .75),
                ("misaligned", [fresh[0], native(line(67, 142), 234),
                                 dict(fresh[-1], rect=dict(fresh[-1]["rect"], x=340))], .75),
                ("no stroke", [line(70, 128), line(67, 142), loot("Ligator Skin", 1)], .75)):
            with self.subTest(name=name):
                fade()
                self.sample(at, *burst)
                self.sample(at+.15, *burst)
                self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))

        fade()
        self.tracker.ingest(dict(covered=True), .70)
        self.sample(.75, *fresh)
        self.sample(.90, *fresh)
        self.assertEqual((self.tracker.gain, self.tracker.item_count), (0, 0))

    def test_invalid_native_ink_cannot_authorize_an_arrival(self):
        row = line(21)
        self.assertIsNone(PickupTracker.parse(packet(dict(row, inkContrast=250))))
        row["rect"]["height"] = 11
        for invalid in (True, -1, 256, 1.5, "240"):
            self.assertIsNone(PickupTracker.parse(packet(dict(row, inkContrast=invalid))))

    def test_stale_exp_pair_cannot_mask_receipt_over_a_confirmed_exp_slot(self):
        awards = (experience(142), experience(156, party=True))
        self.sample(.15, experience(114), experience(128, party=True), *awards)
        self.sample(.45, unknown('fading-party', 128), experience(142), partial=True)
        self.sample(.60, unknown('scenery', 86), partial=True)
        self.sample(.75, line(12, 128), *awards)
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.90, line(12, 128), *awards)
        self.assertEqual(self.tracker.gain, 12)
        self.sample(1.05, line(12, 128), *awards)
        self.assertEqual(self.tracker.gain, 12)

    def test_stale_exp_pair_never_proves_a_hidden_seeded_or_expired_receipt(self):
        awards = (experience(142), experience(156, party=True))
        for above, reveal in (((), .75), ((line(12, 128),), .75),
                              ((experience(128, party=True),), 1.9)):
            with self.subTest(above=above, reveal=reveal):
                self.tracker.reset(0)
                self.sample(.15, *above, *awards)
                self.sample(.60, unknown('scenery', 86), partial=True)
                for at in (reveal, reveal+.15):
                    self.sample(at, line(12, 128), *awards)
                self.assertEqual(self.tracker.gain, 0)

    def test_stale_exp_tail_cannot_credit_two_quantities_in_an_unchanged_slot(self):
        awards = (experience(142), experience(156, party=True))
        self.sample(.15, experience(114), experience(128, party=True), *awards)
        self.sample(.30, unknown('scenery', 86), partial=True)
        for at in (.45, .60):
            self.sample(at, loot('Blue Potion', 1, 128, category='use'), *awards, partial=True)
        self.assertEqual(self.tracker.item_count, 1)
        self.sample(.75, unknown('scenery', 100), partial=True)
        for at in (.90, 1.05):
            self.sample(at, loot('Blue Potion', 7, 128, category='use'), *awards)
        self.assertEqual(self.tracker.item_count, 1)

    def test_fast_scroll_checks_conflicting_slots_before_matching_duplicate_names(self):
        self.sample(.2, anchor('exp-12', 100), line(49, 114), anchor('exp-26', 128),
                    loot('Horny Mushroom Cap', 1, 142), loot('Squishy Liquid', 1))
        self.sample(.4, anchor('exp-12', 86), line(49, 100), anchor('exp-26', 114),
                    loot('Horny Mushroom Cap', 1, 128), loot('Squishy Liquid', 1, 142),
                    loot('Arrows for Crossbows', 17, category='use'))
        # Six slots stay occupied after a burst. Matching the duplicate Squishy
        # Liquid would project the known arrows onto the 28-meso line.
        burst = (loot('Arrows for Crossbows', 17, 86, category='use'), line(14, 100),
                 loot('Squishy Liquid', 1, 114), line(28, 128),
                 loot('Blue Potion', 1, 142, category='use'), loot('Green Mushroom Cap', 1))
        self.sample(.78, *burst)
        self.assertEqual(self.tracker.item_count, 17)
        self.sample(.92, *burst)
        self.assertEqual(self.tracker.item_count, 20)
        self.assertEqual(self.tracker.gain, 42)

    def test_a_late_old_item_above_the_scrolled_baseline_remains_seeded(self):
        old = loot('Bronze Ore', 1)
        scrolled = loot('Bronze Ore', 1, 142)
        hidden = loot('Blue Potion', 3, 128, category='use')
        self.sample(.2, old)
        self.sample(.4, scrolled, line(29), partial=True)
        self.sample(.6, hidden, scrolled, line(29))
        self.sample(.8, hidden, scrolled, line(29))
        self.assertEqual(self.tracker.item_count, 0)
        self.assertEqual(self.tracker.gain, 29)

    def test_changed_quantity_of_the_same_stationary_item_cannot_prove_a_second_pickup(self):
        self.sample(.2)
        self.sample(.4, loot('Blue Potion', 1, category='use'))
        self.sample(.6, loot('Blue Potion', 1, category='use'))
        self.sample(.8, loot('Blue Potion', 7, category='use'))
        self.sample(1, loot('Blue Potion', 7, category='use'))
        self.assertEqual(self.tracker.item_count, 1)
        self.assertEqual(self.tracker.last_item.quantity, 1)

    def test_same_item_with_a_new_quantity_counts_when_an_anchor_proves_scroll(self):
        older = loot('Blue Potion', 1, category='use')
        first = loot('Blue Potion', 1, 142, category='use')
        second = loot('Blue Potion', 7, category='use')
        self.sample(.2)
        self.sample(.4, older)
        self.sample(.6, older)
        self.sample(.8, first, second)
        self.sample(1, first, second)
        self.assertEqual(self.tracker.item_count, 8)

    def test_exact_and_uniquely_clipped_names_confirm_the_same_receipt(self):
        self.tracker.set_catalog(Catalog({'items': [
            {'id': 4000001, 'name': 'Green Mushroom Cap'},
            {'id': 2000103, 'name': 'Green Mushroom Drink'},
        ]}))
        self.sample(.2)
        self.sample(.4, loot('Green Mushroo...', 2))
        self.sample(.6, loot('Green Mushroom Cap', 2))
        self.assertEqual(self.tracker.item_count, 2)
        self.assertEqual(self.tracker.last_item.name, 'Green Mushroom Cap')

    def test_seeded_unknown_amount_is_never_retroactively_credited(self):
        self.sample(.2, unknown('meso-pixels-29'), partial=True)
        self.sample(.4, line(29))
        self.sample(.6, line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.assertIsNone(self.tracker.last_pickup)

    def test_equal_deferred_amounts_are_distinct_only_with_proven_scroll(self):
        self.sample(.2, anchor('baseline'))
        self.sample(.4, anchor('baseline', 142), unknown('meso-pixels-29'), partial=True)
        self.sample(.6, anchor('baseline', 128), unknown('meso-pixels-29', 142),
                    unknown('meso-pixels-29'), partial=True)
        self.sample(.8, anchor('baseline', 128), line(29, 142), line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(1, anchor('baseline', 128), line(29, 142), line(29))
        self.assertEqual(self.tracker.gain, 58)

    def test_identical_visual_anchor_does_not_make_a_gap_when_ocr_spelling_changes(self):
        self.sample(.2, anchor('first-read', visual='same-receipt-pixels'))
        self.sample(.4, anchor('second-read', visual='same-receipt-pixels'), partial=True)
        self.sample(.6, anchor('third-read', visual='same-receipt-pixels'), partial=True)
        self.assertEqual(self.tracker.gaps, 0)
        self.assertEqual(self.tracker.gain, 0)

    def test_partial_duplicate_ties_cannot_recount_a_seeded_recovered_prefix(self):
        # Every appended event shifts older rows upward by exactly 14px.
        # Only 2+1+2+3+3=11 arrived after Start. The old 1000 can never count.
        self.sample(.2, line(1000))
        self.sample(.4, line(2), partial=True)
        self.sample(.6, line(2, 128), line(1, 142), line(2), partial=True)
        self.sample(.8, line(1000, 114), line(2, 128), line(1, 142), line(2))
        self.sample(1, line(1000, 86), line(2, 100), line(1, 114), line(2, 128), line(3, 142), line(3))
        self.sample(1.2, line(1000, 86), line(2, 100), line(1, 114), line(2, 128), line(3, 142), line(3))
        # The first 2 and both trailing 3s have independent birth/confirmation
        # proof. Ambiguous middle duplicates may conservatively be omitted.
        self.assertGreaterEqual(self.tracker.gain, 8)
        self.assertLessEqual(self.tracker.gain, 11)

    def test_a_single_view_burst_is_never_counted_after_fading_to_unknown(self):
        self.sample(.2, anchor('first-baseline'))
        self.sample(.4, line(21, 100), line(30, 128), line(20, 142), anchor('new-bottom'), partial=True)
        self.sample(.6, unknown('meso-pixels-21', 100), unknown('meso-pixels-30', 128),
                    unknown('meso-pixels-20', 142), anchor('new-bottom'), partial=True)
        self.sample(.8, anchor('new-bottom'), partial=True)
        self.assertEqual(self.tracker.gain, 0)

    def test_short_ocr_dropout_is_not_an_empty_log_and_keeps_pending_arrivals(self):
        self.sample(.2, anchor('baseline'))
        self.sample(.4, anchor('baseline', 142), line(29))
        self.sample(.6, partial=True)
        self.sample(.8, anchor('baseline', 142), line(29), partial=True)
        self.assertEqual(self.tracker.gain, 29)
        self.assertEqual(self.tracker.gaps, 0)

    def test_lost_coverage_seeds_visible_messages_instead_of_confirming_old_pending_rows(self):
        self.sample(.2, anchor('baseline'))
        self.sample(.4, anchor('baseline', 142), line(29))
        self.sample(.6, partial=True)
        self.sample(2, anchor('baseline', 142), line(29), partial=True)
        self.sample(2.2, anchor('baseline', 142), line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.assertEqual(self.tracker.gaps, 1)

    def test_covering_window_reseeds_messages_and_rejects_late_pre_cover_results(self):
        self.sample(.2)
        self.sample(.4, line(29))
        self.sample(.6, line(29))
        self.tracker.ingest(dict(valid=False, covered=True, lines=[]), .8)
        self.assertIsNone(self.tracker.lines)
        self.sample(.7, line(1000))
        self.assertIsNone(self.tracker.lines)
        self.sample(1, line(29, 142), line(1000))
        self.sample(1.2, line(29, 142), line(1000))
        self.sample(1.4, line(29, 128), line(1000, 142), line(20))
        self.sample(1.6, line(29, 128), line(1000, 142), line(20))
        self.assertEqual(self.tracker.gain, 49)
        self.assertEqual(self.tracker.gaps, 1)

    def test_duplicate_and_out_of_order_frames_cannot_confirm_a_new_amount(self):
        self.sample(.2)
        self.sample(.6, line(29))
        self.sample(.6, line(29))
        self.sample(.4, line(29))
        self.assertEqual(self.tracker.gain, 0)
        self.sample(.8, line(29))
        self.assertEqual(self.tracker.gain, 29)

    def test_nonfinite_timestamps_and_malformed_geometry_are_rejected(self):
        self.sample(.2)
        for at in (math.nan, math.inf, -math.inf):
            self.tracker.ingest(packet(line(29)), at)
        for fields in (dict(y=-1), dict(x=700, width=200), dict(height=0), dict(width=True)):
            row = line(29)
            row['rect'].update(fields)
            self.tracker.ingest(packet(row), .4)
        row = line(29)
        row['key'] = 'mesos:29000'
        self.tracker.ingest(packet(row), .4)
        self.assertEqual(self.tracker.gain, 0)
        self.assertEqual(self.tracker.last_observation, .2)

    def test_repeated_partial_unknowns_cannot_grow_the_pending_ledger_without_bound(self):
        self.sample(.2, anchor('baseline'))
        for index in range(400):
            self.sample(.4+index*.1, *(unknown(f'frame-{index}-row-{j}', 16+j*14) for j in range(20)), partial=True)
            self.assertLessEqual(len(self.tracker.instances), self.tracker.MAX_TRACKS)
        self.assertEqual(self.tracker.gain, 0)

    def test_long_arrival_stream_keeps_recent_buckets_bounded_and_session_gain_exact(self):
        self.sample(.2)
        visible = []
        expected = 0
        for index in range(1800):
            amount = index+1
            expected += amount
            visible = [line(row['mesos'], row['rect']['y']-14) for row in visible
                       if row['rect']['y']-14 >= 86] + [line(amount)]
            self.sample(.4+index*.2, *deepcopy(visible))
            self.assertLessEqual(len(self.tracker.instances), self.tracker.MAX_TRACKS)
            self.assertLessEqual(len(self.tracker.recent), 301)
        self.sample(.4+1800*.2, *visible)
        self.assertEqual(self.tracker.gain, expected)
        self.assertEqual(self.tracker.last_pickup, 1800)
        self.assertLessEqual(self.tracker.recent_gain, self.tracker.gain)


class DroppedSampleTests(unittest.TestCase):
    @staticmethod
    def native(row, ink):
        return dict(row, inkContrast=ink, rect=dict(row['rect'], height=11))

    def test_new_receipt_above_identical_renewed_awards(self):
        for bright,expected in ((238,34),(126,0)):
            with self.subTest(bright=bright):
                t = PickupTracker()
                t.ingest(packet(self.native(experience(142),120), self.native(experience(156,party=True),115)),1)
                rows = packet(self.native(unknown('dim',100),76), self.native(line(34,128),208),
                              self.native(experience(142),bright),self.native(experience(156,party=True),bright),partial=True)
                t.ingest(rows,1.3)
                self.assertEqual(t.gain,0)
                t.ingest(rows,1.45)
                t.ingest(rows,1.65)
                self.assertEqual(t.gain,expected)

    def test_old_receipt_above_renewed_awards_stays_seeded(self):
        t=PickupTracker()
        for at,brightness in ((1,100),(1.2,240),(1.4,220)):
            t.ingest(packet(self.native(line(34,128),brightness), self.native(experience(142),brightness),
                            self.native(experience(156,party=True),brightness)),at)
        self.assertEqual(t.gain,0)

    def test_bottom_repeat_with_three_shifted_receipts_preserves_pending_item(self):
        n=self.native
        def skin(y,ink):return n(loot('Ligator Skin',1,y),ink)
        t=PickupTracker()
        t.ingest(packet(n(line(65,142),154),skin(156,185)),1)
        t.ingest(packet(n(line(65,128),141),skin(142,169),skin(156,247)),1.16)
        burst=packet(n(line(65,86),117),skin(100,141),skin(114,224),
                     n(line(63,128),225),n(line(63,142),233),skin(156,234))
        t.ingest(burst,1.46)
        self.assertEqual((t.gain,t.item_count),(0,1))
        t.ingest(burst,1.62)
        t.ingest(burst,1.78)
        self.assertEqual((t.gain,t.item_count),(126,2))

    def test_short_lived_receipt_requires_independent_native_pixels(self):
        for first in (line(35),loot('Arrows for Bows',25)):
            for delay,ink,accepted in ((.05,228,True),(.05,240,False),(.02,211,False),(.05,250,False)):
                with self.subTest(first=first,delay=delay,ink=ink):
                    t=PickupTracker()
                    t.ingest(packet(),1)
                    t.ingest(packet(self.native(first,240)),1.2)
                    t.ingest(packet(self.native(first,ink)),1.2+delay)
                    self.assertEqual(t.gain+t.item_count,(first.get('mesos') or 25) if accepted else 0)
