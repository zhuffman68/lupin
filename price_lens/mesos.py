"""Count currency and item receipts from confirmed screen-log arrivals."""
from collections import deque
from dataclasses import asdict, dataclass, replace
import math

from . import pickup_motion
from .domain import clipped_name, key as name_key, unclipped_name


ITEM_CATEGORIES = ('equip', 'use', 'setup', 'etc', 'cash')
MAX_RECEIPT_QUANTITY = 2_147_483_647


@dataclass(frozen=True)
class ItemReceipt:
    name: str
    category: str
    quantity: int

    @property
    def identity(self):
        return self.category, name_key(self.name).replace('…', '...')

    @property
    def literal_key(self):
        category, name = self.identity
        return f'item:{category}:{name}:{self.quantity}'

    @classmethod
    def parse(cls, value):
        if not isinstance(value, dict):
            return None
        name, category, quantity = (value.get(field) for field in ('name', 'category', 'quantity'))
        if (not isinstance(name, str) or not 2 <= len(name) <= 200 or not name.isprintable()
                or name != name.strip() or not any(c.isalpha() for c in name)
                or category not in ITEM_CATEGORIES or type(quantity) is not int
                or quantity < 1):
            return None
        return cls(name, category, quantity)


@dataclass(frozen=True)
class PickupLine:
    key: str
    amount: int | None
    rect: tuple | None = None
    visual: str = ""
    kind: str = "anchor"
    item: ItemReceipt | None = None
    ink_contrast: int | None = None
    reread: tuple | None = None

    @property
    def y(self):
        return self.rect[1] if self.rect else None

    def same(self, other):
        return ((self.key == other.key and self.amount == other.amount)
                or (self.amount is None and other.amount is None
                    and bool(self.visual) and self.visual == other.visual))

    @property
    def literal(self):
        return self.key if self.item else self.amount

    @property
    def unknown(self):
        return self.kind == "unknown" or self.key.startswith("visual:")

    def matches(self, other):
        return self.same(other) or bool(self.visual and self.visual == other.visual)


@dataclass
class Arrival:
    line: PickupLine
    first: float
    last: float
    counted: bool
    proven: bool
    literal_at: float | None = None
    literal_value: int | str | None = None
    first_literal: PickupLine | None = None


class PickupTracker:
    MAX_GAP = 1.5
    MAX_PENDING = 2.0
    MAX_TRACKS = 96
    MAX_ITEM_TYPES = 512
    ROW_PITCH = pickup_motion.ROW_PITCH

    def __init__(self):
        self.metrics = None
        self.catalog = None
        self.catalog_matches = {}
        self.item_revision = 0
        self.reset()

    def reset(self, now=None):
        self.seconds = 0.0
        self.last_tick = now
        self.gain = self.segment_gain = self.gaps = self.segment_gaps = 0
        self.segment_unconfirmed = 0
        self.instances = []
        self.segment_epoch = 0.0
        self.observed = self.segment_observed = self.paused = False
        self.recent = deque()
        self.recent_gain = 0
        self.last_pickup = None
        self.last_item = None
        self.items, self.segment_items = {}, {}
        self.item_count = self.segment_item_count = 0
        self.item_revision += 1
        self.interrupt()

    def set_catalog(self, catalog):
        if catalog is not self.catalog:
            self.catalog = catalog
            self.catalog_matches.clear()

    def catalog_item(self, item):
        if self.catalog is None:
            return None
        identity = item.identity
        if identity not in self.catalog_matches:
            category, name = identity
            candidates = self.catalog.names.get(name, ())
            if not candidates and clipped_name(name):
                prefix = unclipped_name(name)
                if len(prefix) >= 6:
                    candidates = [candidate for label, records in self.catalog.names.items()
                                  if label.startswith(prefix) for candidate in records]
            same_category = []
            for candidate in candidates:
                group = candidate.game_id // 1_000_000
                observed = ITEM_CATEGORIES[group - 1] if 1 <= group <= 5 else ''
                if candidate.cash:
                    observed = 'cash'
                if observed == category:
                    same_category.append(candidate)
            if len(self.catalog_matches) >= self.MAX_ITEM_TYPES:
                self.catalog_matches.clear()
            self.catalog_matches[identity] = same_category[0] if len(same_category) == 1 else None
        return self.catalog_matches[identity]

    def canonical_item(self, item):
        candidate = self.catalog_item(item)
        return replace(item, name=candidate.name) if candidate and candidate.name != item.name else item

    def record_item(self, item):
        self.last_item = item
        identity = item.identity
        for counts in (self.items, self.segment_items):
            previous = counts.get(identity)
            if previous is not None:
                counts[identity] = replace(previous, quantity=previous.quantity + item.quantity)
            elif len(counts) < self.MAX_ITEM_TYPES:
                counts[identity] = item
        self.item_count += item.quantity
        self.segment_item_count += item.quantity
        self.item_revision += 1

    def tick(self, now, connected=True):
        if not math.isfinite(now):
            return
        if self.last_tick is not None:
            delta = now - self.last_tick
            if delta <= 0:
                return
            if connected and not self.paused and delta <= 5:
                self.seconds += delta
        self.last_tick = now

    def note_interruption(self):
        """Count one loss of established coverage until a useful log returns."""
        if self.coverage_active:
            if self.metrics:
                self.metrics.record('pickup.interruption')
            self.gaps += 1
            self.segment_gaps += 1
            self.coverage_active = False

    def _set_instances(self, arrivals):
        # Count retired one-read candidates once, even across many fading
        # frames. Retained tracks are the same Arrival objects as they move.
        # These are readings only. They never supply an amount or item count.
        if self.instances and self.candidate:
            retained = {id(item) for item in arrivals}
            for item in self.instances:
                if (item.proven and not item.counted and item.literal_value is not None
                        and id(item) not in retained):
                    self.segment_unconfirmed += 1
                    if self.metrics:
                        self.metrics.record('pickup.meso_retired' if type(item.literal_value) is int
                                            else 'pickup.item_retired')
        self.instances = arrivals
        self.candidate = any(item.proven and not item.counted for item in arrivals)

    def interrupt(self, *, lost=False):
        if lost:
            self.note_interruption()
        self.coverage_active = False
        self.lines = None
        self._set_instances([])
        self.last_seen = self.last_observation = None
        self.empty_at = None
        self.open_empty = False
        self.complete_lines = None
        self.complete_at = None
        self.scroll_baseline = None
        self.scroll_at = None
        self.fading_end = self.dim_bottom = self.burst_proposal = None
        self.opening_stack = pickup_motion.OpeningStack()

    def pause(self, paused):
        self.paused = paused
        self.interrupt()

    @staticmethod
    def parse(payload):
        if not isinstance(payload, dict) or payload.get("valid") is not True:
            return None
        rows = payload.get("lines")
        if not isinstance(rows, list) or len(rows) > 24:
            return None
        if payload.get("state", "readable") not in ("readable", "empty", "unreadable"):
            return None
        if type(payload.get("partial", False)) is not bool:
            return None
        result = []
        for row in rows:
            if not isinstance(row, dict):
                return None
            key, amount = row.get("key"), row.get("mesos")
            kind = row.get("kind", "meso" if amount is not None else "anchor")
            if kind not in ("meso", "exp", "party_exp", "item", "unknown", "anchor"):
                return None
            if not isinstance(key, str) or not 1 <= len(key) <= 200:
                return None
            if amount is not None and (type(amount) is not int or not 1 <= amount <= MAX_RECEIPT_QUANTITY):
                return None
            if kind == "unknown" and (amount is not None or not key.startswith("visual:")):
                return None
            item = ItemReceipt.parse(row.get('item')) if 'item' in row else None
            if 'item' in row and (item is None or kind != 'item' or amount is not None
                                  or not key.startswith('item:') or len(item.name) > 120
                                  or item.quantity > MAX_RECEIPT_QUANTITY):
                return None
            if item:
                key = item.literal_key
            rect = row.get("rect")
            if rect is not None:
                if not isinstance(rect, dict):
                    return None
                rect = tuple(rect.get(k) for k in ("x", "y", "width", "height"))
                if (any(type(v) is not int for v in rect) or rect[0] < 0 or rect[1] < 0
                        or not 1 <= rect[2] <= 720 or not 1 <= rect[3] <= 40
                        or rect[0] + rect[2] > 720 or rect[1] + rect[3] > 340):
                    return None
                if amount is not None and (row.get("kind") != "meso" or key != f"mesos:{amount}"):
                    return None
            visual = row.get("visualKey", "")
            if not isinstance(visual, str) or len(visual) > 128:
                return None
            contrast = row.get("inkContrast")
            if contrast is not None and (type(contrast) is not int or not 0 <= contrast <= 255
                                         or not rect or rect[3] != 11 or not visual):
                return None
            prior = row.get('priorRead')
            reread = None
            if (isinstance(prior,dict) and contrast is not None and (item or amount)
                    and type(prior.get('atMs')) is int and prior.get('key')==key
                    and isinstance(prior.get('visualKey'),str) and 0<len(prior['visualKey'])<=128
                    and type(prior.get('y')) is int):
                reread = (prior['atMs'],prior['visualKey'],prior['y'])
            result.append(PickupLine(key, amount, rect, visual, kind, item, contrast, reread))
        if payload.get("state") == "empty" and result:
            return None
        return tuple(result)

    @staticmethod
    def match(previous, rows):
        """Match ordered lines with a common upward scroll, retaining duplicates."""
        if not previous or not rows:
            return {}, 0
        spatial = all(item.line.rect for item in previous) and all(row.rect for row in rows)
        if not spatial:
            for size in range(min(len(previous), len(rows)), 0, -1):
                if all(a.line.same(b) for a, b in zip(previous[-size:], rows[:size])):
                    return {i: len(previous)-size+i for i in range(size)}, 0
            return {}, 0
        motion = pickup_motion.native_motion(previous, rows)
        if motion is not None:
            return motion
        offsets = {0}
        for old in previous:
            for row in rows:
                if old.line.matches(row) and -340 <= row.y-old.line.y <= 2:
                    offsets.add(row.y-old.line.y)
        gaps = [b.y-a.y for a, b in zip(rows, rows[1:]) if 6 <= b.y-a.y <= 40]
        pitch = sorted(gaps)[len(gaps)//2] if gaps else PickupTracker.ROW_PITCH
        expected = -max(0, len(rows)-len(previous))*pitch
        last_seen = max(item.last for item in previous)
        recent = [item.line for item in previous if item.last == last_seen and not item.line.unknown]
        visible = {row.y: row for row in rows if not row.unknown}
        best, best_offset, best_score = {}, 0, (-1, 0, 0, 0)
        for offset in offsets:
            mapping, last = {}, -1
            for i, row in enumerate(rows):
                choices = [j for j in range(last+1, len(previous))
                           if previous[j].line.matches(row)
                           and abs(row.y-previous[j].line.y-offset) <= 2]
                if choices:
                    last = min(choices, key=lambda j: abs(row.y-previous[j].line.y-offset))
                    mapping[i] = last
            # A repeated line may match more than one displacement. A short
            # shift is weaker when it puts other visible receipts in slots
            # occupied by different, readable lines. Omitted rows supply no vote.
            conflicts = 0
            for old in recent:
                target = old.y + offset
                if any(not old.matches(visible[y]) for y in range(target-2, target+3) if y in visible):
                    conflicts += 1
            score = (len(mapping), -conflicts, -abs(offset-expected), -abs(offset))
            if score > best_score:
                best, best_offset, best_score = mapping, offset, score
        # A full page of identical EXP awards can make a zero scroll look
        # stronger than the real shift even when it places a receipt over an
        # EXP award. Only override that conflict with an intact old suffix.
        if (abs(best_offset) <= 2 and len(rows) >= 4 and len(rows) == len(previous) == len(recent)
                and all(old.kind in ('exp', 'party_exp') and abs(old.y-row.y) <= 2
                        and not row.unknown for old, row in zip(recent, rows))):
            first = next((i for i, row in enumerate(rows) if row.literal is not None), None)
            if first is not None and first not in best and first < max(best, default=-1):
                for size in range(first, 1, -1):
                    start = len(rows) - size
                    shift = rows[0].y - recent[start].y
                    if shift <= -6 and all(old.matches(row) and abs(row.y-old.y-shift) <= 2
                                          for old, row in zip(recent[start:], rows)):
                        return {i: i+start for i in range(size)}, shift
        return best, best_offset

    @classmethod
    def omitted_slots(cls, rows, previous=(), offset=0):
        # A completely missed band never reaches OCR, so even a nominally
        # complete read can have a hole. Remember only plausible interior
        # slots. A hole cannot itself establish an arrival or an amount.
        slots = []
        for above, below in zip(rows, rows[1:]):
            if not above.rect or not below.rect:
                continue
            distance = below.y - above.y
            steps = round(distance / cls.ROW_PITCH)
            if steps > 1 and abs(distance - steps * cls.ROW_PITCH) <= 2:
                slots.extend(above.y + i * cls.ROW_PITCH for i in range(1, steps))
        # The newest line can be the one the reader missed. Keep its
        # original identity, including an unconfirmed first reading, as
        # long as higher rows have stayed put in this fixed-bottom log.
        if rows and rows[-1].rect and abs(offset) <= 2:
            for prior in previous:
                old = prior.line
                if not old.rect or old.unknown:
                    continue
                distance = old.y + offset - rows[-1].y
                steps = round(distance / cls.ROW_PITCH)
                if steps > 0 and abs(distance - steps * cls.ROW_PITCH) <= 2:
                    slots.append(old.y + offset)
        return slots

    @staticmethod
    def stationary_conflict(previous, row, offset):
        """A different reading at an occupied slot is not an append."""
        if abs(offset) > 2 or not row.rect or row.literal is None:
            return False
        return any(old.line.rect and abs(row.y - old.line.y - offset) <= 2
                   and old.line.literal is not None for old in previous)

    def renewed_stack(self, rows, at, partial):
        """Two fading endings can outlast readable text at the foot of the log."""
        # As the log fades, only a higher, older line may remain readable.
        # Confirm the original bottom from two aligned, dim native strokes.
        # A complete bright stack returning below that remnant is a new burst.
        prior = self.fading_end
        if prior and at - prior[0] > self.MAX_GAP:
            self.fading_end = prior = None
        if not rows or any(row.ink_contrast is None for row in rows):
            return False
        bottom = rows[-1].y
        edge = rows[-1].rect[0] + rows[-1].rect[2]
        if rows[-1].ink_contrast <= 140:
            # Two separate fading observations of the same fixed bottom
            # also locate it when the line immediately above was obscured.
            mark = self.dim_bottom
            if (mark and mark[1:3]==(bottom,edge) and .08<=at-mark[0]<=.65
                    and mark[3]>=rows[-1].ink_contrast+10
                    and (len(rows)==1 or rows[-2].y<=bottom-2*self.ROW_PITCH)
                    and self.scroll_baseline and self.scroll_baseline[-1].y==bottom
                    and at-self.scroll_at<=self.MAX_GAP):
                self.fading_end=(at,bottom,edge)
            self.dim_bottom=(at,bottom,edge,rows[-1].ink_contrast)
        else:
            self.dim_bottom=None
        if prior and bottom >= prior[1] and rows[-1].ink_contrast > 140:
            self.fading_end = None
        elif prior and (bottom, edge) == prior[1:] and rows[-1].ink_contrast <= 140:
            # The upper stamp may fade first. Keep the pair current only
            # while the same dim lower ending remains independently visible.
            self.fading_end = (at, bottom, edge)
        if len(rows) < 2 or any(row.rect[0] + row.rect[2] != edge for row in rows):
            return False
        if ((not prior or bottom >= prior[1]) and bottom - rows[-2].y == self.ROW_PITCH
                and max(row.ink_contrast for row in rows[-2:]) <= 140):
            self.fading_end = (at, bottom, edge)
        return bool(prior and not partial and (bottom, edge) == prior[1:] and self.lines
                    and all(line.rect and line.y < rows[0].y for line in self.lines)
                    and all(not row.unknown and row.ink_contrast >= 210 for row in rows)
                    and all(b.y - a.y == self.ROW_PITCH for a, b in zip(rows, rows[1:])))

    def replacement_proven(self, rows, at):
        # Complete, recent views of a fixed bottom-aligned log can establish
        # a new bottom message even when an entire burst replaced the old log.
        previous = self.complete_lines
        if (not previous or not rows or self.complete_at is None or at-self.complete_at > self.MAX_GAP
                or not all(line.rect for line in previous+rows)):
            return False
        old_bottom, new_bottom = previous[-1], rows[-1]
        # A changed digit on the same stationary item needs independent
        # scroll evidence before it can count as another receipt.
        same_item = (old_bottom.item is not None and new_bottom.item is not None
                     and old_bottom.item.identity == new_bottom.item.identity)
        # With no intervening scroll or blank, two dimming readings at
        # the same position can be one changing silhouette (e.g. 63/83).
        if (len(rows) == 1 and old_bottom.literal is not None and new_bottom.literal is not None
                and old_bottom.ink_contrast is not None and new_bottom.ink_contrast is not None):
            reference = old_bottom.ink_contrast
            if (self.lines and self.lines[-1].y == old_bottom.y and self.lines[-1].unknown
                    and self.lines[-1].ink_contrast is not None
                    and sum(self.lines[-1].rect[::2]) == sum(old_bottom.rect[::2])):
                reference = min(reference, self.lines[-1].ink_contrast)
            # A native item and a currency line have different complete
            # receipt formats. A fresh change of format also rules out digit drift.
            changed_kind = (old_bottom.kind != new_bottom.kind and new_bottom.ink_contrast >= 230
                            and new_bottom.ink_contrast >= reference + 25)
            if not changed_kind and new_bottom.ink_contrast < reference + 40:
                return False
        return (abs(old_bottom.y-new_bottom.y) <= 3 and not same_item
                and not new_bottom.unknown and not old_bottom.matches(new_bottom))

    def remember_log(self, rows, at, *, omitted=False):
        # A gapped read still updates the bottom-replacement guard. Only the
        # burst and bracketed middle-row checks need an intact snapshot.
        if (omitted and rows and rows[-1].rect and self.complete_lines
                and self.complete_lines[-1].rect and rows[-1].y < self.complete_lines[-1].y - 2):
            # Losing the lowest line to a fade does not move the physical
            # bottom of the log. Keep the last complete reference (and its
            # original timestamp) until we actually see that position again.
            return
        self.complete_lines, self.complete_at = rows, at
        if not omitted:
            if (self.scroll_baseline and len(rows)==1 and len(self.scroll_baseline)>=3
                    and rows[0].ink_contrast is not None and self.scroll_baseline[-1].ink_contrast is not None
                    and rows[0].visual==self.scroll_baseline[-1].visual
                    and rows[0].y==self.scroll_baseline[-1].y
                    and rows[0].ink_contrast<self.scroll_baseline[-1].ink_contrast
                    and at-self.scroll_at<=pickup_motion.RECENT_SECONDS):
                return
            self.scroll_baseline, self.scroll_at = rows, at

    def stale_exp_tail(self, rows, at, previous, mapping):
        """Resolve a receipt above an EXP sequence matched only in older frames."""
        if (len(rows) < 3 or len(mapping) != len(rows)-1 or 0 in mapping
                or rows[0].literal is None or not rows[0].rect or not rows[0].visual):
            return None, False
        latest = max(item.last for item in previous)
        if any(rows[i].kind not in ('exp', 'party_exp') or previous[j].last == latest
               or abs(previous[j].line.y-rows[i].y) > 2
               or abs(rows[i].y-rows[i-1].y-self.ROW_PITCH) > 2 for i, j in mapping.items()):
            return None, False
        # The exact fresh pending bottom outranks stale, repeating EXP anchors.
        receipt = rows[0]
        candidates = [i for i, item in enumerate(previous) if item.line.matches(receipt)]
        if len(candidates) == 1:
            pending = previous[candidates[0]]
            if (pending.proven and not pending.counted and pending.last == latest
                    and pending.line.literal == receipt.literal and pending.line.visual == receipt.visual
                    and abs(pending.line.y-rows[-1].y) <= 2):
                return candidates[0], False
        # Rows only travel up. An intact EXP-only suffix at these exact slots
        # rules out a previously hidden receipt moving down into the first one.
        baseline = self.scroll_baseline
        fresh = (not candidates and baseline and at-self.scroll_at <= self.MAX_GAP
                 and len(baseline) >= len(rows)
                 and not any(item.line.literal is not None and item.line.y >= receipt.y-2
                             for item in previous)
                 and all(old.rect and old.kind in ('exp', 'party_exp') and abs(old.y-row.y) <= 2
                         for old, row in zip(baseline[-len(rows):], rows)))
        return None, bool(fresh)

    def scrolled_tail(self, rows, at, previous, mapping):
        """Find the new interval between an observed old bottom and an established arrival."""
        baseline = self.scroll_baseline
        if (not baseline or self.scroll_at is None or at-self.scroll_at > self.MAX_GAP
                or not all(line.rect for line in baseline+rows)):
            return None
        bottom = baseline[-1]
        if (abs(bottom.y-rows[-1].y) > 3 or bottom.unknown
                or any(bottom.matches(line) for line in baseline[:-1])):
            return None
        anchors = [index for index, row in enumerate(rows) if bottom.matches(row)]
        if len(anchors) != 1:
            return None
        index = anchors[0]
        if index not in mapping or rows[index].unknown or bottom.y-rows[index].y < 6:
            return None
        end = max((newer for newer, old in mapping.items()
                   if newer > index and previous[old].proven and not rows[newer].unknown),
                  default=index)
        return range(index+1, end)

    def ingest(self, payload, at):
        if (isinstance(payload, dict) and payload.get("covered") is True
                and math.isfinite(at) and not self.paused
                and (self.last_observation is None or at > self.last_observation)):
            self.interrupt(lost=True)
            self.last_observation = at
            return False
        rows = self.parse(payload)
        if rows is None or not math.isfinite(at) or self.paused:
            return False
        if self.last_observation is not None and at <= self.last_observation:
            return False
        self.last_observation = at
        if self.catalog is not None and any(row.item for row in rows):
            normalized = []
            for row in rows:
                item = self.canonical_item(row.item) if row.item else None
                normalized.append(replace(row, item=item, key=item.literal_key) if item is not row.item else row)
            rows = tuple(normalized)
        partial = payload.get("partial", False) or payload.get("state") == "unreadable"
        if self.metrics:
            self.metrics.record('pickup.unreadable' if partial and not rows else
                                'pickup.partial' if partial else 'pickup.clear')
        just_printed = self.opening_stack.observe(payload, rows, at, partial)
        if partial and not rows:
            # Failed OCR and faded glyphs do not prove that the log is empty.
            return False
        if self.last_seen is not None and at-self.last_seen > self.MAX_GAP:
            self.note_interruption()
            self.lines = None
            self._set_instances([])
            self.fading_end = None
        self.last_seen = at
        if not partial or any(not row.unknown for row in rows):
            self.coverage_active = self.observed = self.segment_observed = True
        if self.lines is None or just_printed:
            self.lines = rows
            if just_printed:
                # The transition proves birth only. Treat this as the first
                # literal observation and wait for a separate confirmation.
                self._set_instances([Arrival(row, at, at, False, True, at, row.literal, row) for row in rows])
            else:
                self._set_instances([Arrival(row, at, at, True, False) for row in rows])
            self.empty_at = None
            self.open_empty = not rows and not partial
            if not partial:
                self.remember_log(rows, at)
            return not self.candidate
        if not rows and self.lines:
            if self.empty_at is None:
                self.empty_at = at
                return False
            if at-self.empty_at < .08:
                return False
            self.lines = ()
            self._set_instances([])
            self.open_empty = True
            self.remember_log((), at)
            self.fading_end = None
            return True
        self.empty_at = None
        previous = [item for item in self.instances
                    if item.counted or at-item.first <= self.MAX_PENDING]
        mapping, offset = self.match(previous, rows)
        retrospective=pickup_motion.confirm_displacement(self.burst_proposal,rows,at,previous)
        self.burst_proposal=None
        if retrospective and offset==0:
            mapping.update(retrospective)
            stamp=previous[next(iter(retrospective.values()))].last
            for i,j in retrospective.items():
                item=previous[j]
                if rows[i].literal is not None and (not item.proven or item.first<stamp):
                    # The older matching row just appeared above the whole
                    # burst. Preserve its seeded/credited state and give the
                    # two new literal readings their own arrival.
                    previous[j]=Arrival(item.line,stamp,stamp,False,True,stamp,rows[i].literal)
                    if self.metrics:
                        self.metrics.record('pickup.recovered')
                        self.metrics.record('pickup.item_candidate' if rows[i].item else 'pickup.meso_candidate')
        elif offset==0:
            self.burst_proposal=pickup_motion.displaced_tail(previous,rows,at)
        if offset==0 and self.candidate:
            mapping=pickup_motion.returning_pair(previous,rows,mapping,at) or mapping
        pending, fresh_head = self.stale_exp_tail(rows, at, previous, mapping)
        if pending is not None:
            mapping, offset = {0: pending}, rows[0].y - previous[pending].line.y
        recovered = pickup_motion.recover_readings(previous,rows,mapping,offset,at)
        if partial:
            pickup_motion.attach_projected(previous,rows,mapping,offset,at)
        omitted = self.omitted_slots(rows, previous, offset) if mapping and not partial else ()
        if (not mapping and not partial and rows and rows[-1].ink_contrast is not None
                and rows[-1].ink_contrast<180 and offset==0):
            # A lone dim upper remnant can outlast the whole bottom. Keep
            # recent lower receipts at their measured slots so a fading
            # copy that returns there cannot be mistaken for a new append.
            omitted = tuple(p.line.y for p in previous if p.line.ink_contrast is not None
                            and p.line.literal is not None and p.line.y>rows[-1].y
                            and (p.line.y-rows[-1].y)%self.ROW_PITCH==0
                            and at-p.last<=pickup_motion.RECENT_SECONDS)
        # A lone clear bottom does not prove that the row above faded
        # completely. Keep the immediately adjoining confirmed receipt as
        # a possible motion anchor. It must still match a future literal.
        if (not partial and offset==0 and len(rows)==1 and 0 in mapping
                and rows[0].ink_contrast is not None and not rows[0].unknown
                and rows[0].ink_contrast < pickup_motion.FRESH_INK):
            bottom=rows[0]
            above=bottom.y-self.ROW_PITCH
            if any(p.counted and p.line.ink_contrast is not None and p.line.y==above
                   and p.line.literal is not None and not p.line.matches(bottom)
                   and p.line.ink_contrast<pickup_motion.FRESH_INK
                   and sum(p.line.rect[::2])==sum(bottom.rect[::2])
                   and at-p.last<=pickup_motion.RECENT_SECONDS for p in previous):
                omitted=(*omitted,above)
        bottom_changed = self.replacement_proven(rows, at)
        if (not mapping and not partial and bottom_changed and len(rows)==1
                and rows[0].ink_contrast is not None and rows[0].ink_contrast>=230
                and any(p.proven and not p.counted and p.line.literal is not None
                        and p.line.y==rows[0].y and p.line.kind!=rows[0].kind for p in previous)):
            # Allow a later frame to reveal the displaced pair. Preserve
            # their original coordinates and times until movement is proven.
            omitted=(rows[0].y,rows[0].y-self.ROW_PITCH)
        renewed = self.renewed_stack(rows, at, partial)
        replacement = not mapping and (bottom_changed or renewed)
        burst = None
        if offset >= -2 and not replacement:
            burst = pickup_motion.fresh_tail(rows, at, previous, self.scroll_baseline, self.scroll_at)
        if burst is None and offset == 0 and mapping and all(item.line.rect for item in previous):
            burst = pickup_motion.renewed_exp_awards(previous, rows, mapping, at)
        if burst is not None:
            mapping = {i: j for i, j in mapping.items() if i < burst}
        tail = max(mapping, default=-1)
        # A complete replacement proves the fresh suffix. A dim fragment
        # separated from it by a missing slot can be an older receipt.
        first_new = burst if burst is not None else 0
        if replacement and rows[-1].ink_contrast is not None:
            for i in range(len(rows) - 1, 0, -1):
                old = rows[i-1]
                if (old.ink_contrast is None or old.unknown or
                        (rows[i].y-old.y > self.ROW_PITCH+2
                         and old.ink_contrast + 40 < rows[-1].ink_contrast)):
                    first_new = i
                    break
        old_end = max((item.line.y for item in previous if item.line.ink_contrast is not None), default=None)
        scroll_tail = self.scrolled_tail(rows, at, previous, mapping) if tail+1 > len(mapping) else None
        current, batch = [], 0
        for index, row in enumerate(rows):
            independent = False
            if index in mapping:
                item = previous[mapping[index]]
                independent = index in recovered or pickup_motion.independent_sample(item, row, at)
                if index in recovered and self.metrics:
                    self.metrics.record('pickup.reread')
                if (offset<=-self.ROW_PITCH and index-1 in mapping and not item.proven
                        and not item.counted and item.literal_value is not None
                        and row.literal==item.literal_value and row.visual==item.line.visual
                        and row.ink_contrast is not None and item.line.ink_contrast is not None
                        and item.line.ink_contrast>=230 and row.ink_contrast<item.line.ink_contrast
                        and current[-1].first==item.first and current[-1].proven
                        and current[-1].counted and current[-1].line.literal is not None
                        and current[-1].line.kind!=row.kind
                        and row.y-current[-1].line.y==self.ROW_PITCH):
                    # Both rows arrived together, then the confirmed one
                    # carried its obscured neighbour up by the same amount.
                    item.proven=True
                item.line = (replace(item.line, rect=row.rect, visual=row.visual)
                             if row.unknown else row)
                item.last = at
                # An unknown bottom row may survive several partial frames. A
                # clear, changed bottom receipt can now establish its birth.
                if (bottom_changed and index == len(rows) - 1 and not item.proven and not item.counted
                        and item.first > self.complete_at
                        and not any(old.matches(row) for old in self.complete_lines)):
                    item.proven = True
            else:
                in_scrolled_tail = scroll_tail is not None and index in scroll_tail
                appended = (mapping and index > tail
                            and (offset >= -2 or old_end is None or row.ink_contrast is None
                                 or row.y > old_end + offset + 2)
                            and not self.stationary_conflict(previous, row, offset))
                # A single scroll can expose dim older rows above a bright
                # new burst. Their reappearance alone cannot prove an arrival.
                if (appended and offset < -2 and row.ink_contrast is not None
                        and rows[-1].ink_contrast is not None and rows[-1].ink_contrast >= 230
                        and row.ink_contrast + 40 < rows[-1].ink_contrast):
                    appended = False
                proven = (self.open_empty or bool(appended)
                          or ((replacement or burst is not None) and index >= first_new)
                          or in_scrolled_tail or (index == 0 and fresh_head))
                # Rows without geometry cannot safely reinterpret a wholesale
                # replacement. Partial spatial rows can wait for a clear view.
                seeded = not proven and (not row.rect or not partial)
                item = Arrival(row, at, at, seeded, proven)
            literal = row.literal
            if literal is not None and item.literal_value != literal:
                if self.metrics and item.proven and not item.counted and item.literal_value is None:
                    self.metrics.record('pickup.item_candidate' if row.item else 'pickup.meso_candidate')
                item.literal_value = literal
                item.literal_at = at
                item.first_literal = row
            confirmed = (at-item.first >= .08 and (literal is None or at-item.literal_at >= .08))
            if (not item.counted and item.proven and not row.unknown
                    and (confirmed or independent)):
                item.counted = True
                if self.metrics and literal is not None:
                    self.metrics.record('pickup.item_confirmed' if row.item else 'pickup.meso_confirmed')
                batch += row.amount or 0
                if row.amount:
                    self.last_pickup = row.amount
                if row.item:
                    self.record_item(row.item)
                self.open_empty = False
            current.append(item)
        if partial or omitted:
            used = set(mapping.values())
            for index, item in enumerate(previous):
                if index not in used and at-item.last <= self.MAX_PENDING:
                    if not partial and (not item.line.rect or not any(
                            abs(item.line.y + offset - y) <= 2 for y in omitted)):
                        continue
                    if item.line.rect and offset:
                        x, y, w, h = item.line.rect
                        item.line = replace(item.line, rect=(x, y+offset, w, h))
                    current.append(item)
            if all(item.line.rect for item in current):
                current.sort(key=lambda item: (item.line.y, item.first))
        self._set_instances(current[-self.MAX_TRACKS:])
        self.lines = rows
        if not partial:
            self.remember_log(rows, at, omitted=bool(omitted))
        elif (rows and rows[-1].ink_contrast is not None and not rows[-1].unknown
              and current and any(item.line is rows[-1] and item.counted for item in current)):
            # An unreadable upper row cannot invalidate a twice-observed
            # fixed bottom. Keep the intact scroll baseline separate.
            self.remember_log(rows, at, omitted=True)
        if batch:
            self.gain += batch
            self.segment_gain += batch
            second = int(self.seconds)
            if self.recent and self.recent[-1][0] == second:
                self.recent[-1] = (second, self.recent[-1][1]+batch)
            else:
                self.recent.append((second, batch))
            self.recent_gain += batch
        self.trim_recent()
        return not self.candidate

    def fresh(self, now):
        return self.last_seen is not None and 0 <= now-self.last_seen <= self.MAX_GAP

    def rate(self, now):
        self.trim_recent()
        duration = min(self.seconds, 300)
        return self.recent_gain/duration*60 if self.observed and duration >= 10 else None

    def trim_recent(self):
        cutoff = int(self.seconds)-300
        while self.recent and self.recent[0][0] <= cutoff:
            self.recent_gain -= self.recent.popleft()[1]

    def checkpoint(self, *, final=False):
        # A map checkpoint keeps its live tracks. Only a completed watch
        # retires still-pending readings that can no longer be confirmed.
        if final:
            self.interrupt()
        result = dict(mesos=self.segment_gain if self.segment_observed else None,
                      meso_seconds=max(0, self.seconds-self.segment_epoch),
                      meso_basis="pickups", pickup_gaps=self.segment_gaps,
                      pickup_gap_basis="interruptions", pickup_unconfirmed=self.segment_unconfirmed,
                      item_quantity=self.segment_item_count if self.segment_observed else None,
                      items_picked_up=[asdict(item) for item in self.segment_items.values()] if self.segment_observed else None)
        self.segment_gain = self.segment_gaps = self.segment_unconfirmed = 0
        self.segment_observed = False
        self.segment_items.clear()
        self.segment_item_count = 0
        self.segment_epoch = self.seconds
        return result
