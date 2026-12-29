"""Training summaries and sparse local samples. No capture or network access."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from .domain import WORLD
from .mesos import ItemReceipt


def elapsed(row):
    value = row.get('session_seconds')
    return row['seconds'] if value is None else value


def raw_time(row):
    value = row.get('raw_exp_seconds')
    return row['seconds'] if value is None else value


def hourly(amount, seconds, minimum=0):
    if amount is not None and seconds > 0 and seconds >= minimum:
        return amount * 3600 / seconds


def summarize(rows):
    """Weight each metric by its own clock. Wallet deltas are never income."""
    pickups = [r for r in rows if r.get('meso_basis') == 'pickups' and r.get('mesos') is not None]
    items = [r for r in rows if r.get('item_quantity') is not None]
    return dict(seconds=sum(r['seconds'] for r in rows),
                session_seconds=sum(elapsed(r) for r in rows),
                raw_exp_seconds=sum(raw_time(r) for r in rows),
                exp=sum(r['exp'] for r in rows), progress=sum(r['progress'] for r in rows),
                lost=sum(r.get('lost', 0) for r in rows),
                levels=sum(max(0, r['end_level'] - r['start_level']) for r in rows),
                approximate_exp=any(r.get('approximate_exp') for r in rows),
                raw_exp_gaps=sum(r.get('raw_exp_gaps', 0) for r in rows),
                item_quantity=sum(r['item_quantity'] for r in items) if items else None,
                item_seconds=sum(r.get('meso_seconds', 0) for r in items),
                meso_basis='pickups', mesos=sum(r['mesos'] for r in pickups) if pickups else None,
                meso_seconds=sum(r.get('meso_seconds', 0) for r in pickups))


def sessions(rows):
    groups = defaultdict(list)
    for r in sorted(rows, key=lambda r:r['started']):
        groups[r.get('session_id') or r['id']].append(r)
    result = []
    for group in groups.values():
        first, last = group[0], group[-1]
        row = dict(first, parts=group, end_level=last['end_level'], reason=last['reason'])
        if len(group) > 1:
            row.update(summarize(group))
            row['map_name'] = f"{first['map_name']}  +{len(group)-1}"
        result.append(row)
    return result[::-1]


def period_rows(rows, days, now=None):
    if not days:
        return rows
    today = (now or datetime.now()).date()
    since = today - timedelta(days=days-1)
    return [r for r in rows if since <= datetime.fromtimestamp(r['started']).date() <= today]


def combined_items(rows):
    counts = Counter()
    for part in rows:
        for value in part.get('items_picked_up') or ():
            item = ItemReceipt.parse(value)
            if item:
                counts[item.category, item.name] += item.quantity
    return [ItemReceipt(name, category, qty) for (category, name), qty in counts.most_common()]


def loot_values(receipts, resolve, cached, records, now):
    """Current NPC and market alternatives, never summed together."""
    values = []
    for receipt in receipts:
        item = resolve(receipt)
        npc = market = None
        if item and not item.cash and not item.per_set:
            entry = records.get(item.game_id)
            if entry and entry[0].name == item.name:
                body = entry[1]
                price = body.get('price')
                if type(price) is int and price > 0 and not (body.get('stats') or {}).get('notSale'):
                    npc = price * receipt.quantity
            quote = cached(item)
            if (quote and quote.game_id == item.game_id and quote.world == WORLD
                    and quote.condition == 'clean' and not quote.per_set and quote.price
                    and quote.price > 0 and quote.fresh(now)):
                market = round(quote.price * receipt.quantity)
        values.append((receipt, npc, market))
    return sorted(values, key=lambda row: -(row[2] or row[1] or 0))


# Each point holds segment-local cumulative amounts, measured times, breaks
# and a sparse list of new receipts. Store item names only once per segment.
TIME, EXP, PCT, MESO, ITEMS, READ, RAW, LEVEL, GAP, DROPS = range(10)
STEP = 10
MAX_POINTS = 2160


class Timeline:
    def __init__(self):
        self.identity = uuid4().hex
        self.finished = []
        self.reset_segment()

    def reset_segment(self):
        self.points = []
        self.names = {}
        self.previous = {}
        self.step = STEP
        self.next_at = STEP
        self.gaps = (0, 0, 0)

    def point(self, run, pickups, seconds):
        gaps = (run.gaps, run.raw_exp_gaps, pickups.segment_gaps)
        flags = sum(1 << i for i, (a,b) in enumerate(zip(gaps, self.gaps)) if a != b)
        drops = {}
        for key, item in pickups.segment_items.items():
            delta = item.quantity - self.previous.get(key, 0)
            if delta > 0:
                drops[str(self.names.setdefault(key,len(self.names)))] = delta
        return [round(seconds,3),run.exp,round(run.progress,5),
                pickups.segment_gain if pickups.segment_observed else None,
                pickups.segment_item_count if pickups.segment_observed else None,
                round(run.seconds,3),round(raw_time(vars(run)),3),run.end_level,flags,drops]

    def sample(self, run, pickups, *, final=False):
        seconds = max(0, pickups.seconds-pickups.segment_epoch)
        if not run or not final and seconds < self.next_at:
            return
        point = self.point(run,pickups,seconds)
        if self.points and point[TIME] == self.points[-1][TIME]:
            self.merge(self.points.pop(),point)
        self.points.append(point)
        self.previous = {key:item.quantity for key,item in pickups.segment_items.items()}
        self.gaps = run.gaps,run.raw_exp_gaps,pickups.segment_gaps
        if len(self.points) >= MAX_POINTS:
            self.points = [self.merge(a,b) for a,b in zip(self.points[::2],self.points[1::2])]
            self.step *= 2
        self.next_at = (int(seconds/self.step)+1)*self.step

    @staticmethod
    def merge(a,b):
        b[GAP] |= a[GAP]
        for key, qty in a[DROPS].items():
            b[DROPS][key] = b[DROPS].get(key,0)+qty
        return b

    def data(self, run, pickups=None):
        points = self.points
        if pickups is not None:
            end = self.point(run,pickups,max(0,pickups.seconds-pickups.segment_epoch))
            if not points or end[TIME] > points[-1][TIME]:
                points = points + [end]
            elif end[TIME] == points[-1][TIME]:
                points = points[:-1] + [self.merge(points[-1],end)]
        return dict(names=list(self.names), points=points)

    def finish(self,run,pickups):
        self.sample(run,pickups,final=True)
        run.session_id = self.identity
        run._timeline = self.data(run)
        self.finished.append((run.map_name,run.start_level,run._timeline))
        self.reset_segment()

    def live(self,run,pickups):
        parts = list(self.finished)
        if run:
            parts.append((run.map_name,run.start_level,self.data(run,pickups)))
        return parts


@dataclass(frozen=True)
class Series:
    points: list
    markers: list
    best: float | None
    recent: float | None


def series(parts, metric, *, cumulative=False, item=None):
    """Build a five-minute curve from measured deltas, splitting at gaps."""
    points, markers, window = [], [], []
    best = recent = None
    base = total = amount = duration = 0
    first = 0
    for name, start_level, data in parts:
        if not data:
            continue
        if base:
            markers.append((base, name.split(': ')[-1]))
        prev = [0]*10
        level = start_level
        lookup = {tuple(key):str(i) for i,key in enumerate(data['names'])}
        selected = lookup.get(item)
        for p in data['points']:
            x = base+p[TIME]
            if level != p[LEVEL]:
                markers.append((x, f'Lv. {p[LEVEL]}'))
                level = p[LEVEL]
            clock = RAW if metric == EXP else READ if metric == PCT else TIME
            flags = 3 if metric == EXP else 1 if metric == PCT else 4
            dt = p[clock]-prev[clock]
            change = (p[metric] or 0)-(prev[metric] or 0)
            if metric == ITEMS and item is not None:
                change = p[DROPS].get(selected,0)
            total += change
            if p[GAP]&flags or p[metric] is None or dt <= 0:
                window.clear()
                first = 0
                duration = amount = 0
                recent = None
                points.append((x,None))
            else:
                window.append((dt,change))
                duration += dt
                amount += change
                while duration > 300 and first < len(window):
                    size,gain = window[first]
                    excess = min(size,duration-300)
                    amount -= gain*excess/size
                    duration -= excess
                    if excess >= size:
                        first += 1
                    else:
                        window[first] = size-excess,gain*(1-excess/size)
                recent = hourly(amount,duration,30 if metric in (EXP,PCT) else 10)
                if duration >= 299.999:
                    best = max(best, recent) if best is not None else recent
                points.append((x,total if cumulative else recent))
            prev = p
        base += prev[TIME]
    return Series(points,markers,best,recent)
