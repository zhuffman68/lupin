"""Compare like-for-like saved map segments without modifying history."""
from collections import defaultdict
from dataclasses import dataclass
from statistics import median


@dataclass(frozen=True)
class Comparison:
    character: str
    level: int
    name: str
    count: int
    seconds: float
    exp_minute: float
    mesos_minute: float | None
    pickup_count: int


def excluded(row, raw):
    if not row['character'] or not row['map_name'] or row['map_name']=='Unlabelled map':
        return 'Character or map missing'
    if row['start_level'] != row['end_level']:
        return 'Level changed'
    measured=measured_time(row,raw)
    if measured < 300:
        return 'Less than five measured minutes'
    active=row.get('session_seconds')
    if (active and measured < .9*active) or (not active and (row['gaps'] or raw and row.get('raw_exp_gaps'))):
        return 'Insufficient measured time'
    return ''


def measured_time(row, raw):
    if raw and row.get('raw_exp_seconds') is not None:
        return row['raw_exp_seconds']
    return row['seconds']


def compare_maps(rows, raw=False):
    """Median per-run rates. Never mix levels, characters or wallet deltas."""
    samples=defaultdict(list)
    for row in rows:
        if not excluded(row, raw):
            samples[row['character'],row['start_level'],row['map_name']].append(row)
    result=[]
    for key, group in samples.items():
        times=[measured_time(row,raw) for row in group]
        rates=[row['exp' if raw else 'progress']*60/seconds for row,seconds in zip(group,times)]
        pickups=[row['mesos']*60/row['meso_seconds'] for row in group
                 if row.get('meso_basis')=='pickups' and row.get('mesos') is not None
                 and (row.get('meso_seconds') or 0)>=300]
        result.append(Comparison(*key,len(group),sum(times),median(rates),
                                 median(pickups) if pickups else None,len(pickups)))
    return sorted(result,key=lambda item:(item.character.casefold(),-item.level,
                                         -item.exp_minute,item.name.casefold()))
