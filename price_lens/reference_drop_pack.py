"""Decode the reviewed Classic World drop index shared by Prices and Database."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from .domain import WORLD
from .reference_drop_notes import _https_url, _label


PACK_FILE = Path(__file__).with_name('resources') / 'classic-drop-pack-v1.json'
PACK_URL = 'https://raw.githubusercontent.com/zhuffman68/lupin/main/price_lens/resources/' + PACK_FILE.name
MAX_PACK_BYTES = 4 * 1024 * 1024
MAX_PACK_REPORTS = 20_000
NOTICE_METHODS = {
    'activity': 'Activity reward', 'cash-crate': 'Cash Shop crate', 'cash-shop': 'Cash Shop',
    'event': 'Seasonal event', 'exchange': 'Exchange', 'package': 'Package reward',
    'quest': 'Quest objective', 'shop': 'NPC shop',
}


@dataclass(frozen=True)
class DropPack:
    revision: int
    published_on: str
    digest: str
    rows: tuple[dict, ...]
    boxes: tuple[dict, ...]
    notices: tuple[dict, ...]
    unavailable: tuple[dict, ...]
    releases: tuple[dict, ...] = ()
    quests: tuple[dict, ...] = ()


def _date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError('Expected a drop pack date in YYYY-MM-DD format')
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError('Expected a drop pack date in YYYY-MM-DD format')
    return result


def _entry(raw):
    if not isinstance(raw, dict) or set(raw) != {'id', 'name'}:
        raise ValueError('Invalid drop pack identity')
    identity, name = raw['id'], raw['name']
    if type(identity) is not int or not 0 < identity <= 2_147_483_647 or not _label(name, 160):
        raise ValueError('Invalid drop pack ID or name')
    return identity, name


def _provenance(group, published_on):
    source_name, source_url = group.get('source_name'), group.get('source_url')
    evidence = group.get('evidence')
    if (evidence not in ('official', 'firsthand', 'reference') or not _label(source_name, 160)
            or not _https_url(source_url) or _date(group.get('checked_on')) > published_on):
        raise ValueError('Invalid drop pack evidence')
    context = group.get('context', '')
    if context != '' and not _label(context, 220):
        raise ValueError('Invalid drop pack context')
    basis = dict(source='drop-pack', source_name=source_name, source_url=source_url,
                 evidence=evidence, checked_on=group['checked_on'])
    if context:
        basis['context'] = context
    if 'event_ends_on' in group:
        basis['event_ends_on'] = _date(group['event_ends_on']).isoformat()
    return basis


def _group_items(group, capacity):
    items = group.get('items')
    if not isinstance(items, list) or not 0 < len(items) <= capacity:
        raise ValueError('Invalid drop pack item count')
    return items


def _samples(group):
    samples = group.get('samples', [])
    if not isinstance(samples,list) or len(samples)>MAX_PACK_REPORTS:
        raise ValueError('Invalid observation list')
    out={}
    for sample in samples:
        if not isinstance(sample,dict):
            raise ValueError('Invalid drop observation')
        identity, kills, observed=(sample.get(k) for k in ('id','kills','observed'))
        build=sample.get('build')
        if (any(type(n) is not int for n in (identity,kills,observed)) or identity in out
                or not 0 < observed <= kills <= 2_147_483_647
                or _date(sample.get('date')) > _date(group['checked_on'])
                or group.get('evidence') != 'firsthand' or not _label(build,80)):
            raise ValueError('Invalid drop sample')
        out[identity]=dict(kills=kills,observed=observed,rate=100*observed/kills,
                           date=sample['date'],build=build)
    return out


def _decode_groups(groups, subject, published_on, limit):
    if not isinstance(groups, list) or len(groups) > limit:
        raise ValueError('Invalid drop pack report count')

    rows = {}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError('Invalid drop pack report group')
        subject_id, subject_name = _entry(group.get(subject))
        basis = _provenance(group, published_on)
        samples = _samples(group)
        if subject == 'box':
            if samples:raise ValueError('Box contents cannot be monster samples')
            basis.update(kind='box', id=subject_id, name=subject_name,
                         basis=basis.get('context', basis['source_name']))
        else:
            basis.update(monster_id=subject_id, monster_name=subject_name, category='item', rate=None)
            if 'quest_only' in group:
                if type(group['quest_only']) is not bool:
                    raise ValueError('Invalid quest drop flag')
                basis['quest'] = group['quest_only']
        for raw_item in _group_items(group, limit - len(rows)):
            item_id, item_name = _entry(raw_item)
            pair = subject_id, item_id
            if subject == 'box' and subject_id == item_id:
                raise ValueError('A box cannot be its own reward')
            if pair in rows:
                raise ValueError('Duplicate drop pack relationship')
            rows[pair] = dict(basis, item_id=item_id, item_name=item_name)
            if item_id in samples:
                rows[pair].update(samples.pop(item_id))
        if samples:
            raise ValueError('Sample without a matching item')
    return tuple(rows.values())


def _decode_notices(groups, published_on, limit):
    if not isinstance(groups, list) or len(groups) > limit:
        raise ValueError('Invalid acquisition notice count')
    rows = []
    used = set()
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError('Invalid acquisition notice')
        slug, name, method = group.get('id'), group.get('name'), group.get('method')
        if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', slug) or slug in used:
            raise ValueError('Invalid acquisition notice ID')
        if not _label(name, 160) or not isinstance(method, str) or method not in NOTICE_METHODS:
            raise ValueError('Invalid acquisition method')
        used.add(slug)
        basis = _provenance(group, published_on)
        basis.update(kind='notice', id=slug, name=name, method=method)
        if 'target' in group:
            target = group['target']
            if not isinstance(target, dict) or target.get('kind') not in ('items', 'monsters', 'quests', 'maps'):
                raise ValueError('Invalid acquisition target')
            target_id, target_name = _entry(dict(id=target.get('id'), name=target.get('name')))
            basis['target'] = dict(kind=target['kind'], id=target_id, name=target_name)
        seen = set()
        for raw_item in _group_items(group, limit - len(rows)):
            item_id, item_name = _entry(raw_item)
            if item_id in seen:
                raise ValueError('Duplicate acquisition notice item')
            seen.add(item_id)
            rows.append(dict(basis, item_id=item_id, item_name=item_name))
    return tuple(rows)


def _decode_unavailable(groups, published_on, limit):
    if not isinstance(groups, list) or len(groups) > limit:
        raise ValueError('Invalid unavailable item count')
    rows = {}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError('Invalid unavailable item evidence')
        basis = _provenance(group, published_on)
        if not basis.get('context') or 'event_ends_on' in basis:
            raise ValueError('Unavailable items require a reason')
        for raw_item in _group_items(group, limit - len(rows)):
            item_id, name = _entry(raw_item)
            if item_id in rows:
                raise ValueError('Duplicate unavailable item')
            rows[item_id] = dict(basis, item_id=item_id, item_name=name)
    return tuple(rows.values())


def _decode_releases(groups, published_on, limit):
    if not isinstance(groups, list) or len(groups) > limit:
        raise ValueError('Invalid release confirmation count')
    records = {}
    for group in groups:
        if not isinstance(group, dict) or group.get('kind') not in ('items', 'monsters', 'maps', 'quests'):
            raise ValueError('Invalid release confirmation group')
        basis = _provenance(group, published_on)
        released = _date(group.get('released_on'))
        if (basis['evidence'] not in ('official', 'firsthand') or released > _date(basis['checked_on'])
                or 'event_ends_on' in basis):
            raise ValueError('Release confirmation needs dated positive evidence')
        entries = group.get('entries')
        if not isinstance(entries, list) or not 0 < len(entries) <= limit - len(records):
            raise ValueError('Invalid release confirmation entry count')
        for entry in entries:
            identity, name = _entry(entry)
            key = group['kind'], identity
            if key in records:
                raise ValueError('Duplicate release confirmation')
            records[key] = dict(basis, kind=group['kind'], id=identity, name=name,
                                released_on=released.isoformat())
    return tuple(records.values())


def _decode_quests(groups, published_on, limit):
    """Reviewed index entries and officially dated events, keyed by exact title."""
    if not isinstance(groups, list) or len(groups) > limit:
        raise ValueError('Invalid quest index')
    entries = {}
    for group in groups:
        if not isinstance(group, dict) or set(group) - {
            'source_name', 'source_url', 'checked_on', 'evidence', 'alias', 'starts_on', 'entries'
        }:
            raise ValueError('Invalid quest index group')
        basis = _provenance(group, published_on)
        alias = group.get('alias', '')
        if alias != '' and not _label(alias, 160):
            raise ValueError('Invalid questline alias')
        start = _date(group['starts_on']).isoformat() if 'starts_on' in group else None
        if start and basis['evidence'] != 'official':
            raise ValueError('A scheduled event requires an official start date')
        rows = group.get('entries')
        if not isinstance(rows, list) or not 0 < len(rows) <= limit - len(entries):
            raise ValueError('Invalid quest index length')
        for row in rows:
            # A few published titles have a trailing space. Retain it for
            # exact comparisons, without relaxing any item or monster rules.
            if not isinstance(row, dict) or set(row) != {'id', 'name'}:
                raise ValueError('Invalid quest record')
            identity, name = row['id'], row['name']
            if (type(identity) is not int or not 0 < identity <= 2_147_483_647 or identity in entries
                    or not isinstance(name, str) or len(name) > 160 or not _label(name.rstrip(' '), 160)
                    or (start and not name.startswith('[Event] '))):
                raise ValueError('Invalid or duplicate quest identity')
            entries[identity] = dict(basis, id=identity, name=name, alias=alias, starts_on=start)
    return tuple(entries.values())


def decode_drop_pack(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_PACK_BYTES:
        raise ValueError('Invalid drop pack size')
    document = json.loads(raw)
    if (not isinstance(document, dict) or type(document.get('schema_version')) is not int
            or document['schema_version'] != 1 or document.get('market') != WORLD):
        raise ValueError('Wrong drop pack schema or world')
    revision = document.get('revision')
    published_on = _date(document.get('published_on'))
    if type(revision) is not int or not 0 < revision <= 2_147_483_647 or published_on > datetime.now(timezone.utc).date():
        raise ValueError('Invalid drop pack revision or publication date')
    drops = _decode_groups(document.get('reports'), 'monster', published_on, MAX_PACK_REPORTS)
    boxes = _decode_groups(document.get('boxes', []), 'box', published_on, MAX_PACK_REPORTS - len(drops))
    notices = _decode_notices(document.get('acquisitions', []), published_on, MAX_PACK_REPORTS - len(drops) - len(boxes))
    unavailable = _decode_unavailable(document.get('unavailable', []), published_on,
                                      MAX_PACK_REPORTS - len(drops) - len(boxes) - len(notices))
    releases = _decode_releases(document.get('releases', []), published_on,
                                MAX_PACK_REPORTS - len(drops) - len(boxes) - len(notices) - len(unavailable))
    quests = _decode_quests(document.get('quest_index', []), published_on,
                            MAX_PACK_REPORTS - sum(map(len, (drops, boxes, notices, unavailable, releases))))
    if {r['id'] for r in releases if r['kind']=='quests'}.intersection(q['id'] for q in quests):
        raise ValueError('Conflicting quest confirmation groups')
    if not drops and not boxes and not notices and not releases and not quests:
        raise ValueError('Empty drop pack')
    return DropPack(revision, published_on.isoformat(), hashlib.sha256(raw).hexdigest(), drops, boxes, notices, unavailable, releases, quests)
