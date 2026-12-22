"""Match the native 11-pixel pickup log as its rows scroll and fade.

The functions here only associate observations. They never create amounts,
item names, or credits. Non-native font sizes use the general ledger matcher.
"""

ROW_PITCH = 14
RECENT_SECONDS = .65
FRESH_INK = 210
STRONG_CHANGE = 40


def _shifted_pending(previous, active, rows):
    """A pending bottom receipt can move above a new burst in one capture."""
    bottom = rows[-1]
    j, old = active[bottom.y]
    if (old.literal is None or not previous[j].proven or previous[j].counted
            or old.ink_contrast < FRESH_INK or bottom.ink_contrast < FRESH_INK):
        return None
    # A previously dim copy higher in the log can have the same name.
    # Follow only a unique fading copy with a contiguous brighter tail.
    matches = [i for i, row in enumerate(rows[:-1])
               if row.literal == old.literal and row.visual == old.visual
               and 135 <= row.ink_contrast <= old.ink_contrast - 6]
    if len(matches) != 1:
        return None
    anchor = matches[0]
    moving = rows[anchor]
    # Repeated fresh copies can occur in a stationary stack. Veto a
    # move if another recent copy could already be at the proposed slot.
    if any(line.matches(old) and moving.y <= line.y < bottom.y
           and line.ink_contrast + STRONG_CHANGE >= moving.ink_contrast for _, line in active.values()):
        return None
    tail = rows[anchor + 1:]
    if (any(row.unknown or row.ink_contrast < moving.ink_contrast + 4
            or row.y != moving.y + k * ROW_PITCH for k, row in enumerate(tail, 1))
            or not any(row.y in active and not active[row.y][1].matches(row)
                       for row in tail)):
        return None
    if len(tail) == 1 and (tail[0].matches(old) or tail[0].ink_contrast < moving.ink_contrast + 12):
        return None
    delta = bottom.y - moving.y
    mapping = {anchor: j}
    for i, row in enumerate(rows[:anchor]):
        if row.unknown or row.y + delta not in active:
            continue
        prior, line = active[row.y + delta]
        if previous[prior].last < previous[j].last:
            # A missing older slot can predate the pending arrival's own
            # scroll. It is no longer a vote for this displacement.
            continue
        if not row.matches(line):
            return None
        mapping[i] = prior
    return mapping, -delta


def attach_projected(previous, rows, mapping, offset, at):
    """Bind an occluded receipt to the movement proved by its neighbours.

    A brief unknown may have the same exact glyphs as a pending literal.
    Keeping both tracks makes the next unmasked reading look ambiguous.
    This step only carries the existing track; unknowns never confirm it.
    """
    if offset > -ROW_PITCH or len(mapping)<2:
        return
    for index in range(min(mapping)+1, max(mapping)):
        row=rows[index]
        if index in mapping or not row.unknown or not row.visual or row.ink_contrast is None:
            continue
        candidates=[j for j,p in enumerate(previous)
                    if p.proven and p.line.literal is not None and p.line.visual==row.visual
                    and p.line.rect and p.line.y+offset==row.y and p.line.rect[::2]==row.rect[::2]
                    and at-p.last<=RECENT_SECONDS and j not in mapping.values()]
        if len(candidates)==1:
            mapping[index]=candidates[0]


def native_motion(previous, rows):
    """Use fading and a shared displacement to resolve repeating log text."""
    if not previous or not rows or rows[-1].ink_contrast is None:
        return None
    edge = rows[-1].rect[0] + rows[-1].rect[2]
    if any(row.ink_contrast is None or row.rect[0] + row.rect[2] != edge for row in rows):
        return None
    latest = max(item.last for item in previous)
    # Keep the latest readable observation per slot through a short
    # occlusion. Older retained candidates don't get a displacement vote.
    active = {}
    for i, item in enumerate(previous):
        line = item.line
        if (line.ink_contrast is None or line.unknown or latest - item.last > RECENT_SECONDS
                or line.rect[0] + line.rect[2] != edge):
            continue
        if line.y not in active or previous[active[line.y][0]].last < item.last:
            active[line.y] = (i, line)
    bottom = rows[-1]
    if bottom.y not in active:
        return None
    old = active[bottom.y][1]
    pending = _shifted_pending(previous, active, rows)
    if pending is not None:
        return pending
    gain = bottom.ink_contrast - old.ink_contrast
    same_receipt = (bottom.literal is not None and bottom.literal == old.literal
                    and bottom.rect[0] == old.rect[0])
    obscured = bottom.unknown and old.literal is not None
    repeated = len(active) == len(previous) and (
        all(line.matches(old) for _, line in active.values())
        or all(row.matches(bottom) for row in rows))
    if same_receipt and gain < 0:
        shifted = repeated_bottom_shift(previous, active, rows)
        if shifted:
            return shifted
    if (same_receipt and gain < 0) or (gain <= -6 and (obscured or repeated)):
        # Fading changes the pixel hash. A dimming, unreadable bottom
        # can veto a scroll, but can never confirm an amount or a move.
        still = {}
        for index, row in enumerate(rows):
            options = (j for j, item in enumerate(previous)
                       if item.line.y == row.y and item.line.matches(row))
            best = max(options, key=lambda j: previous[j].last, default=None)
            if best is not None:
                still[index] = best
        return (still, 0) if still or obscured else None
    if (bottom.unknown and bottom.ink_contrast < 150 and
            all(row.ink_contrast < FRESH_INK for row in rows)
            and any(not row.unknown and row.y in active and active[row.y][1].matches(row)
                    for row in rows)):
        # A partial fade can reveal a higher copy of the same EXP pair.
        # Disallow a speculative scroll when it would make a dim receipt
        # drift up and return to its original fixed slot on the next view.
        return {i:active[row.y][0] for i,row in enumerate(rows)
                if row.y in active and active[row.y][1].matches(row)}, 0
    if bottom.unknown and gain < 10 and all(
            row.unknown or row.ink_contrast < FRESH_INK for row in rows):
        # One surviving older row can match a duplicate farther down.
        # A stack of fading, unreadable endings cannot prove that move.
        observed = [r for r in rows if not r.unknown]
        if len(observed) == 1 and observed[0].y not in active:
            return {}, 0
    if bottom.unknown or gain < 10 or bottom.ink_contrast < FRESH_INK:
        return None
    # Only a fresh contiguous suffix and independently shifted older
    # rows support a scroll. An unreadable older slot supplies no vote.
    first = len(rows)
    for row in reversed(rows):
        if (row.unknown or row.ink_contrast < FRESH_INK
                or row.ink_contrast < old.ink_contrast + 10
                or row.y != bottom.y - (len(rows) - first) * ROW_PITCH):
            break
        first -= 1
    if first == len(rows):
        return None
    # If a line drops out, an older repeated EXP award can favor a
    # shorter displacement. A whole new pair replacing two different
    # occupied slots cannot be the old bottom scrolling up and getting
    # much brighter. Never use a change in quantity as that evidence.
    if len(rows)-first == 2 and old.literal is not None:
        upper, lower = rows[-2:]
        prior = active.get(upper.y)
        if (prior and upper.literal is not None and lower.literal is not None
                and upper.kind != prior[1].kind and lower.kind != old.kind
                and min(upper.ink_contrast, lower.ink_contrast) >= old.ink_contrast + 20
                and previous[active[bottom.y][0]].counted
                and (upper.literal == old.literal or upper.ink_contrast >= prior[1].ink_contrast+20)
                and all(r.unknown or r.ink_contrast < min(upper.ink_contrast,lower.ink_contrast)-20
                        for r in rows[:first])):
            shift=-2*ROW_PITCH
            aligned={}
            for i,r in enumerate(rows[:first]):
                source=active.get(r.y-shift)
                if not source or r.unknown:
                    continue
                if not source[1].matches(r):
                    break
                aligned[i]=source[0]
            else:
                return aligned,shift
    if not first:
        return None
    delta = (len(rows) - first) * ROW_PITCH
    # A newer, verified bottom can outlive the anchors from a prior scroll.
    # Ignore older slots only when this exact bottom moves up one line,
    # fades, and a different bright literal takes its former place.
    moving = rows[first-1]
    fixed = active.get(moving.y)
    shifted_bottom = (delta == ROW_PITCH and old.literal is not None
                      and bottom.literal is not None and not bottom.matches(old)
                      and not (old.item and bottom.item and old.item.identity == bottom.item.identity)
                      and previous[active[bottom.y][0]].last == latest
                      and moving.y+delta == bottom.y and moving.visual == old.visual
                      and moving.literal == old.literal and moving.ink_contrast+8 <= old.ink_contrast
                      and (not fixed or not fixed[1].matches(old)
                           or moving.ink_contrast > fixed[1].ink_contrast+8))
    mapping = {}
    for index, row in enumerate(rows[:first]):
        if row.unknown or row.y + delta not in active:
            continue
        j, prior = active[row.y + delta]
        if shifted_bottom and previous[j].last < latest:
            continue
        if not prior.matches(row) or row.ink_contrast > prior.ink_contrast + 6:
            return None
        mapping[index] = j
    displaced = any(rows[i].y not in active or not active[rows[i].y][1].matches(rows[i])
                    for i in mapping if previous[mapping[i]].line.ink_contrast>=rows[i].ink_contrast+8)
    if mapping and (displaced or len(mapping) >= 2 or active[bottom.y][0] in mapping.values()
                    or len(rows) - first >= 2 and gain >= STRONG_CHANGE):
        # Reattach proven, briefly omitted rows at their projected slots.
        for index, row in enumerate(rows[:first]):
            if index in mapping or row.unknown:
                continue
            options = [j for j, item in enumerate(previous)
                       if item.line.y == row.y + delta and item.line.matches(row)]
            if len(options) == 1:
                mapping[index] = options[0]
        return mapping, -delta
    return None


def fresh_tail(rows, at, previous, baseline, baseline_at):
    """Locate a bright burst that displaced a dim stack behind a partial read."""
    if (not baseline or len(rows) < 2 or at - baseline_at > .9
            or rows[-1].ink_contrast is None or rows[-1].ink_contrast < 220
            or not all(old.ink_contrast is not None and not old.unknown for old in baseline)):
        return None
    bottom = rows[-1]
    edge = bottom.rect[0] + bottom.rect[2]
    if bottom.y != baseline[-1].y or any(edge != row.rect[0] + row.rect[2] for row in baseline):
        return None
    # Never replay a partly confirmed burst using an older baseline.
    if any(item.proven and item.first > baseline_at for item in previous):
        return None
    rise = 25 if at-baseline_at>RECENT_SECONDS else STRONG_CHANGE
    bright = max(230 if rise==25 else FRESH_INK, max(row.ink_contrast for row in baseline) + rise)
    first = len(rows)
    for row in reversed(rows):
        if (row.unknown or row.ink_contrast is None or row.ink_contrast < bright
                or row.rect[0] + row.rect[2] != edge
                or row.y != bottom.y - (len(rows) - first) * ROW_PITCH):
            break
        first -= 1
    if len(rows) - first < 2:
        return None
    # Brightness alone is not proof. Require two displaced slots
    # and at least one new literal. A changed quantity doesn't qualify.
    occupied = {line.y: line for line in baseline}
    changed = []
    for row in rows[first:]:
        old = occupied.get(row.y)
        if not old or old.matches(row):
            continue
        if not (old.item and row.item and old.item.identity == row.item.identity):
            changed.append(row)
    # An older baseline requires a larger contiguous burst that replaced
    # three independently occupied positions.
    needed=3 if at-baseline_at>RECENT_SECONDS else 2
    if len(changed) >= needed and any(row.literal is not None and not any(
            row.matches(old) for old in baseline) for row in changed):
        return first
    return None


def returning_pair(previous, rows, mapping, at):
    """Reattach a pending receipt only between two independently seen rows.

    An occlusion can hide the old bottom as a fresh one appears. If the
    preceding line also returns exactly one slot up and the replacement
    stays fixed, there is a unique place for that missing receipt.
    """
    if len(rows)<3 or len(mapping)!=1 or len(rows)-1 not in mapping:
        return None
    before, middle, bottom = rows[-3:]
    latest = previous[mapping[len(rows)-1]]
    if (not latest.proven or latest.line.ink_contrast is None or latest.line.y!=bottom.y or latest.line.visual!=bottom.visual
            or any(r.ink_contrast is None or r.literal is None for r in rows[-3:])
            or bottom.y-middle.y!=ROW_PITCH or middle.y-before.y!=ROW_PITCH
            or bottom.ink_contrast < FRESH_INK or middle.ink_contrast+STRONG_CHANGE>bottom.ink_contrast
            or len({r.literal for r in rows[-3:]})!=3):
        return None
    pair=[]
    for row in (before,middle):
        matches=[j for j,p in enumerate(previous) if p.line.literal==row.literal
                 and p.line.visual==row.visual and p.line.ink_contrast is not None
                 and p.line.rect[0]==row.rect[0] and p.line.y==row.y+ROW_PITCH
                 and row.ink_contrast<=p.line.ink_contrast and at-p.last<=1.0]
        if len(matches)!=1:
            return None
        pair.append(matches[0])
    anchor, pending = (previous[j] for j in pair)
    if (not anchor.counted or not pending.proven or pending.counted
            or pending.last>=latest.first or anchor.last>=latest.first
            or any(p.line.y==middle.y and p.line.literal==middle.literal for p in previous)):
        return None
    return {len(rows)-3:pair[0],len(rows)-2:pair[1],**mapping}


def displaced_tail(previous, rows, at):
    """Retain one possible burst until an obscured old anchor reappears."""
    if (not previous or not rows or len(rows)>8 or rows[-1].ink_contrast is None
            or rows[-1].ink_contrast<230):
        return None
    latest=max(p.last for p in previous)
    old=tuple(p.line for p in previous if p.last==latest)
    if (not old or any(r.ink_contrast is None or r.unknown for r in old)
            or old[-1].y!=rows[-1].y or at-latest>.45):
        return None
    bright=max(r.ink_contrast for r in old)+12
    count=0
    for row in reversed(rows):
        if (row.unknown or row.ink_contrast is None or row.ink_contrast<bright
                or row.y!=old[-1].y-count*ROW_PITCH):
            break
        count+=1
    if count<2 or not any(r.literal is not None for r in rows[-count:]):
        return None
    return at, old, rows[-count:]


def confirm_displacement(proposal, rows, at, previous):
    """A returning anchor must move exactly as far as the entire proposed burst."""
    if not proposal:
        return None
    stamp, old, tail=proposal
    n=len(tail)
    if not .08<=at-stamp<=.45 or len(rows)<=n or any(r.ink_contrast is None for r in rows):
        return None
    for first,second in zip(tail,rows[-n:]):
        if (second.ink_contrast is None or second.y!=first.y or second.visual!=first.visual
                or second.key!=first.key or second.ink_contrast>first.ink_contrast+6):
            return None
    slots={r.y:r for r in old}
    aligned=False
    for r in rows[:-n]:
        if r.unknown:continue
        source=slots.get(r.y+n*ROW_PITCH)
        if not source:continue
        if (r.ink_contrast is None or not source.matches(r) or source.visual!=r.visual
                or r.ink_contrast>source.ink_contrast-8 or r.ink_contrast+10>=rows[-1].ink_contrast):
            return None
        if r.y not in slots or not slots[r.y].matches(r):
            aligned=True
    if not aligned:return None
    # The earlier view must still own every matching slot. No new receipt
    # is inferred at a position that was already proven during that view.
    result={}
    for i,r in enumerate(rows[-n:],len(rows)-n):
        choices=[j for j,p in enumerate(previous) if p.line.y==r.y and p.line.visual==r.visual
                 and p.line.key==r.key and p.last==stamp]
        if len(choices)!=1:return None
        result[i]=choices[0]
    return result


def repeated_bottom_shift(previous, active, rows):
    """Resolve a repeated bottom by following a whole fading receipt sequence."""
    bottom = rows[-1]
    if len(rows) < 5 or bottom.literal is None or bottom.ink_contrast < FRESH_INK:
        return None
    latest = previous[active[bottom.y][0]].last
    # Require the last three receipts to travel together. A single repeated
    # item, a changed digit or an EXP pattern cannot establish this shift.
    suffix = [active.get(bottom.y - n * ROW_PITCH) for n in (2, 1, 0)]
    if (not all(suffix) or any(previous[j].last != latest or line.literal is None
                              for j, line in suffix)
            or len({line.kind for _, line in suffix}) < 2):
        return None
    candidates = []
    for end in range(2, len(rows) - 2):
        delta = bottom.y - rows[end].y
        if delta != (len(rows) - end - 1) * ROW_PITCH:
            continue
        if any(row.unknown or row.key != line.key or row.y + delta != line.y
               or row.ink_contrast + 8 > line.ink_contrast
               for row, (_, line) in zip(rows[end-2:end+1], suffix)):
            continue
        tail = rows[end+1:]
        if (any(row.literal is None or row.ink_contrast < FRESH_INK
                or row.y != rows[end].y + n * ROW_PITCH
                for n, row in enumerate(tail, 1))
                or not any(row.y in active and row.kind != active[row.y][1].kind
                           for row in tail)):
            continue
        mapping = {}
        for i, row in enumerate(rows[:end+1]):
            source = active.get(row.y + delta)
            if row.unknown or not source:
                continue
            j, line = source
            if line.key != row.key or row.ink_contrast > line.ink_contrast + 6:
                break
            mapping[i] = j
        else:
            candidates.append((mapping, -delta))
    return candidates[0] if len(candidates) == 1 else None


def renewed_exp_awards(previous, rows, mapping, at):
    """Spot a new receipt above repeated EXP awards after a missing frame.

    Two old, independently readable awards must have been replaced by a much
    brighter pair in the same slots. A lone bright row is never sufficient.
    """
    if len(rows) < 3 or not previous or rows[-1].ink_contrast is None:
        return None
    edge = sum(rows[-1].rect[::2])
    first = len(rows)
    for row in reversed(rows):
        if (row.unknown or row.ink_contrast is None or row.ink_contrast < 200
                or row.y != rows[-1].y - (len(rows) - first) * ROW_PITCH
                or sum(row.rect[::2]) != edge):
            break
        first -= 1
    burst = rows[first:]
    if (len(burst) < 3 or burst[0].literal is None or first in mapping
            or any(row.kind not in ('exp', 'party_exp') for row in burst[-2:])):
        return None
    # A repeated/renamed or formerly covered receipt may be returning in place.
    # Require two positively observed, renewed EXP slots below all receipts.
    renewed = set()
    for index, row in enumerate(burst, first):
        if row.literal is not None:
            if any(old.line.literal is not None and old.line.y >= row.y
                   and (old.line.matches(row) or (old.line.item and row.item
                        and old.line.item.identity == row.item.identity)) for old in previous):
                return None
            renewed.clear()
            continue
        if index not in mapping:
            continue
        anchor = previous[mapping[index]]
        old = anchor.line
        if (old.ink_contrast is not None and old.kind in ('exp', 'party_exp')
                and old.key == row.key and old.y == row.y and sum(old.rect[::2]) == edge
                and row.ink_contrast >= old.ink_contrast + 70
                and 0 <= at - anchor.last <= RECENT_SECONDS):
            renewed.add(old.kind)
    return first if len(renewed) == 2 else None


def independent_sample(item, row, at):
    """A short interval needs visible change even across intermediate crops."""
    old = item.first_literal or item.line
    if (item.counted or not item.proven or row.literal is None or item.literal_at is None
            or old.literal != row.literal or old.visual != row.visual
            or old.ink_contrast is None or row.ink_contrast is None
            or not 40 <= round((at - item.literal_at)*1000) < 80
            or item.line.visual!=old.visual or old.rect[::2] != row.rect[::2]):
        return False
    # A held frame or retry has no independent fade or displacement evidence.
    return (old.y == row.y and old.ink_contrast >= row.ink_contrast + 4
            or old.y > row.y and (old.y-row.y) % ROW_PITCH == 0
            and old.ink_contrast >= row.ink_contrast)


class OpeningStack:
    """Prove a newly printed first stack after misleading scenery in the log.

    This is a one-shot transition. Once a readable row or even a possible
    native ending has been seen, only the ordinary ledger can credit arrivals.
    """
    def __init__(self):
        self.region = None
        self.first = self.last = None
        self.closed = False

    def observe(self, payload, rows, at, partial):
        if self.closed:
            return False
        region = payload.get('_sample_region')
        if not isinstance(region, tuple) or len(region) != 5:
            self.closed = True
            return False
        if region != self.region or self.last is not None and at - self.last > .20:
            self.region, self.first, self.last = region, None, None
        if (payload.get('nativeCapAbsent') is True
                and all(row.unknown and row.ink_contrast is None for row in rows)):
            if self.first is None:
                self.first = at
            self.last = at
            return False
        self.closed = True
        if (self.last is None or self.last - self.first < .04 or partial or not rows
                or any(r.unknown or r.ink_contrast is None or r.ink_contrast < 235 for r in rows)):
            return False
        _, _, _, width, height = region
        edge = sum(rows[-1].rect[::2])
        return (3 <= width - edge <= 48 and rows[-1].y + 11 < height
                and all(sum(row.rect[::2]) == edge and row.y == rows[0].y + n * ROW_PITCH
                        for n,row in enumerate(rows)))

def recover_readings(previous, rows, mapping, offset, at):
    """Accept an earlier literal only on its own unresolved, proven arrival."""
    recovered = set()
    for i,row in enumerate(rows):
        if not row.reread or row.literal is None:
            continue
        stamp,visual,y = row.reread
        if (not 40 <= round(at*1000)-stamp <= 250 or row.y-y != offset
                or offset>0 or offset%ROW_PITCH
                or sum(other.literal==row.literal for other in rows)!=1):
            continue
        if offset and not any(not rows[k].unknown and not previous[j].line.unknown
                              and rows[k].y-previous[j].line.y==offset
                              for k,j in mapping.items()):
            continue
        choices = [j for j,p in enumerate(previous)
                   if p.proven and not p.counted and p.literal_value is None
                   and p.line.unknown and p.line.visual==visual and p.line.y==y
                   and p.line.rect[::2]==row.rect[::2] and round(p.last*1000)==stamp
                   and p.line.ink_contrast is not None and row.ink_contrast<=p.line.ink_contrast+6]
        if len(choices)!=1:
            continue
        j=choices[0]
        if (not offset and round(at*1000)-stamp < 80
                and previous[j].line.ink_contrast < row.ink_contrast+4):
            continue
        if mapping.get(i,j)!=j or any((k-i)*(v-j)<=0 for k,v in mapping.items() if k!=i):
            continue
        if any(p.line.literal==row.literal and p.line.y is not None and p.line.y>=row.y
               for p in previous):
            continue
        mapping[i]=j
        recovered.add(i)
    return recovered
