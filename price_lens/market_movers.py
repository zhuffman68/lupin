"""Market-wide changes calculated from the shared daily archive."""
from dataclasses import dataclass
import json
import zlib

from .domain import Item, WORLD, item_name_matches
from .market_archive import DAY, utc_day


PERIODS = (DAY, 7 * DAY)
MIN_SALES = 15
MIN_MESO_CHANGE = 5_000
RANK_LIMIT = 10


@dataclass(frozen=True)
class PriceMove:
    item: Item
    price: int
    previous_price: int
    sales: int
    previous_sales: int

    @property
    def change(self):
        return self.price - self.previous_price

    @property
    def percent(self):
        return self.change / self.previous_price * 100


@dataclass(frozen=True)
class MoversWindow:
    baseline_at: float | None = None
    compared: int = 0
    gainers: tuple[PriceMove, ...] = ()
    decliners: tuple[PriceMove, ...] = ()


@dataclass(frozen=True)
class MoversReport:
    published_at: float
    earliest_at: float | None
    windows: dict[int, MoversWindow]


def compare_samples(current, earlier, catalog, baseline_at):
    gainers, decliners = [], []
    compared = 0
    for identity, (name, unit, price, count) in current.items():
        previous = earlier.get(identity)
        item = catalog.by_id.get(int(identity))
        if (previous is None or item is None or min(count, previous[3]) < MIN_SALES
                or unit != previous[1] or (unit == 'set') != item.per_set
                or not item_name_matches(item, name) or not item_name_matches(item, previous[0])):
            continue
        compared += 1
        move = PriceMove(item, price, previous[2], count, previous[3])
        if move.change >= MIN_MESO_CHANGE:
            gainers.append(move)
        elif move.change <= -MIN_MESO_CHANGE:
            decliners.append(move)
    gainers.sort(key=lambda move: (-move.percent, -move.change, move.item.game_id))
    decliners.sort(key=lambda move: (move.percent, move.change, move.item.game_id))
    return MoversWindow(baseline_at, compared, tuple(gainers[:RANK_LIMIT]), tuple(decliners[:RANK_LIMIT]))


def read_movers(cache, published, catalog, guard=lambda: None):
    day = utc_day(published)
    targets = tuple(day - period // DAY for period in PERIODS)
    with cache.connect() as db:
        db.execute('BEGIN')
        earliest, = db.execute(
            'SELECT MIN(published_at) FROM market_daily_days WHERE world=? AND published_at <= ?',
            (WORLD, published),
        ).fetchone()
        saved = {date: (stamp, encoded) for date, stamp, encoded in db.execute(
            'SELECT day, published_at, samples FROM market_daily_days '
            'WHERE world=? AND day IN (?, ?, ?) AND published_at <= ?',
            (WORLD, day, *targets, published))}
    current = json.loads(zlib.decompress(saved[day][1])) if day in saved else {}
    windows = {}
    for period, target in zip(PERIODS, targets):
        guard()
        checkpoint = saved.get(target)
        windows[period] = MoversWindow()
        if checkpoint:
            stamp, encoded = checkpoint
            earlier = json.loads(zlib.decompress(encoded))
            windows[period] = compare_samples(current, earlier, catalog, stamp)
    return MoversReport(published, earliest, windows)
