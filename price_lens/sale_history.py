"""Bounded daily MesoWatch sale reports from an exact, validated item detail."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from statistics import median


HISTORY_DAYS = 30
SPARSE_SALES = 4
MAX_MESOS = 2_147_483_647


@dataclass(frozen=True)
class SaleDay:
    date: date
    median: float
    count: int
    prices: tuple[int, ...] = ()


@dataclass(frozen=True)
class SaleHistory:
    checked_at: float
    published_at: float
    days: tuple[SaleDay, ...]

    @property
    def through(self):
        return datetime.fromtimestamp(self.published_at, timezone.utc).date()


def parse_sale_history(rows, published, checked):
    if not isinstance(rows, list) or len(rows) > HISTORY_DAYS:
        return None
    through = datetime.fromtimestamp(published, timezone.utc).date()
    start = through - timedelta(days=HISTORY_DAYS - 1)
    days = {}
    for row in rows:
        if not isinstance(row, dict):
            return None
        raw_date = row.get('date')
        if not isinstance(raw_date, str) or len(raw_date) != 10:
            return None
        try:
            day = date.fromisoformat(raw_date)
        except ValueError:
            return None
        if day.isoformat() != raw_date or not start <= day <= through or day in days:
            return None
        price, count = row.get('median'), row.get('sold')
        if (type(price) not in (int, float) or not 0 < price <= MAX_MESOS
                or type(count) is not int or not 1 <= count <= 100_000_000):
            return None
        samples = row.get('prices')
        # Only use individual prices when they reproduce the day’s count and
        # median. Source-normalized prices already use the exact item/set basis.
        if (2 <= count <= SPARSE_SALES and isinstance(samples, list) and len(samples) == count
                and all(type(value) is int and 0 < value <= MAX_MESOS for value in samples)
                and median(samples) == price):
            prices = tuple(sorted(samples))
        else:
            prices = ()
        days[day] = SaleDay(day, price, count, prices)
    return SaleHistory(checked, published, tuple(days[day] for day in sorted(days)))


def encode_history(history):
    if history is None:
        return None
    return {'published_at': history.published_at, 'checked_at': history.checked_at,
            'days': [dict(date=day.date.isoformat(), median=day.median, sold=day.count, prices=list(day.prices))
                     for day in history.days]}


def decode_history(record, checked):
    if not isinstance(record, dict):
        return None
    seen, published = record.get('checked_at'), record.get('published_at')
    if (type(seen) not in (int, float) or not 0 < seen <= checked
            or type(published) not in (int, float) or not 0 < published <= seen + 300):
        return None
    return parse_sale_history(record.get('days'), published, seen)
