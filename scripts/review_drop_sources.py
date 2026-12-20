#!/usr/bin/env python3
"""Compare public Classic World observations with the pack. No publishing or user data."""
import argparse
from collections import defaultdict
from contextlib import closing
import hashlib
import html
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from price_lens.http_json import get_bytes
from price_lens.reference_data import API, _rows, validate_meta
from price_lens.reference_indexes import QUEST_HELPERS
from price_lens.reference_drop_pack import PACK_FILE, decode_drop_pack


OPEN_DATA = 'https://classicmaple.wiki/data/'
BASELINE = Path(__file__).with_name('drop-catalog-baseline.json')
KINDS = ('items', 'monsters')
CATALOG_FILES = (*KINDS, 'quests')


def public(url):
    data=get_bytes(url)
    if not data:raise ValueError('Empty public export')
    return data


def catalog(database=None):
    if database:
        with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('BEGIN')
            meta = validate_meta(json.loads(db.execute("SELECT value FROM metadata WHERE key='manifest'").fetchone()[0]))
            files = dict(db.execute("SELECT name,payload FROM files WHERE name IN ('items.json','monsters.json','quests.json')"))
    else:
        meta = validate_meta(json.loads(public(API+'meta.json')))
        files = {kind+'.json': public(API+kind+'.json') for kind in CATALOG_FILES}
    return meta['data_updated_at'], {kind:_rows(meta,kind+'.json',files[kind+'.json']) for kind in CATALOG_FILES}


def baseline(stamp, data):
    # Track changes to the ID binding without bundling a second name catalog.
    result={'as_of':stamp}
    for kind in KINDS:
        values={}
        for row in data[kind]:
            binding=[row['name']]
            if kind=='monsters':
                binding.extend((row.get('level'),row.get('hp')))
            values[str(row['id'])]=hashlib.sha256(json.dumps(binding).encode()).hexdigest()[:16]
        result[kind]=values
    return result


def message(label, names):
    names=sorted(names)
    print(f'\n{label} ({len(names)})')
    for value in names[:100]:
        print('  '+html.escape(' '.join(str(value).split())[:180]))
    if len(names)>100:
        print(f'  {len(names)-100} more')


def compare_catalog(pack, data, stamp):
    before=json.loads(BASELINE.read_text())
    now=baseline(stamp,data)
    print('Catalog date',stamp,'· reviewed baseline',before['as_of'])
    for kind in KINDS:
        prior,latest=before[kind],now[kind]
        labels={str(r['id']):r['name'] for r in data[kind]}
        message('New '+kind, (f'{k} {labels[k]}' for k in latest.keys()-prior.keys()))
        message('Removed '+kind+' IDs', prior.keys()-latest.keys())
        message('Changed '+kind+' identities or stats',
                (f'{k} {labels[k]}' for k in prior.keys() & latest.keys() if prior[k]!=latest[k]))
    names={k:{r['id']:r['name'] for r in data[k]} for k in KINDS}
    reviewed = {(row['id'],row['name']) for row in pack.quests}
    reviewed.update((row['id'],row['name']) for row in pack.releases if row['kind']=='quests')
    catalog_quests = {(row['id'],row['name']) for row in data['quests'] if row['name'].strip()}
    message('New or renamed quests needing review',
            (f'{k} {n}' for k,n in catalog_quests - reviewed - QUEST_HELPERS))
    message('Removed or renamed quest evidence',
            (f'{k} {n}' for k,n in reviewed - catalog_quests))
    message('Pack links needing identity review', (
        f"{r['monster_name']} → {r['item_name']}" for r in pack.rows
        if names['monsters'].get(r['monster_id'])!=r['monster_name']
        or names['items'].get(r['item_id'])!=r['item_name']))


def compare_samples(pack, monsters, items, data=None):
    if not all(isinstance(seq,list) and 0<len(seq)<=20000 for seq in (monsters,items)):
        raise ValueError('Missing open export')
    item_names={r['id']:r['name'] for r in items}
    if len(item_names)!=len(items):
        raise ValueError('Duplicate item slug')
    # These exports use slugs. A name-only comparison may flag a change
    # for review but can never populate a canonical ID in a release.
    expected=defaultdict(list)
    for row in pack.rows:
        expected[row['monster_name'],row['item_name']].append(row)
    observed,changed,new,ambiguous=set(),set(),set(),set()
    known=defaultdict(list)
    if data:
        for monster in data['monsters']:
            known[monster['name'],monster.get('level'),monster.get('hp')].append(monster['id'])
    for monster in monsters:
        for row in monster.get('drops',[]):
            if row['item'] in ('meso','nothing'):continue
            key=(monster['name'],item_names[row['item']])
            pair=' → '.join(key)
            matches=expected.get(key,[])
            if key in observed or len(matches)>1:
                ambiguous.add(pair)
            observed.add(key)
            if data:
                ids=known[monster['name'],monster.get('level'),monster.get('hp')]
                if len(ids)!=1 or matches and ids[0]!=matches[0]['monster_id']:
                    ambiguous.add(pair)
            if not matches:
                new.add(pair)
                continue
            counts=(row['sample_drops'],row['sample_kills'],row['observed_on'][:10],row['build'])
            if not any((r.get('observed'),r.get('kills'),r.get('date'),r.get('build'))==counts for r in matches):
                changed.add(pair)
    if not observed:raise ValueError('No item observations in export')
    missing={' → '.join(k) for k,rows in expected.items() if k not in observed and
             any(r.get('build') and r.get('rate') is not None for r in rows)}
    return dict(new=new,changed=changed,missing=missing,ambiguous=ambiguous)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,help='Use only the two hash-verified catalog files from this local DB')
    parser.add_argument('--wiki-dir',type=Path,help='Read downloaded public items.json and monsters.json')
    parser.add_argument('--pack',type=Path,default=PACK_FILE)
    parser.add_argument('--previous-pack',type=Path)
    parser.add_argument('--write-baseline',type=Path,help='Explicit local maintenance step after review')
    args=parser.parse_args()
    pack=decode_drop_pack(args.pack.read_bytes())
    print(f'Classic World · pack r{pack.revision} · {len(pack.rows)} direct relationships')
    issues=[]
    if args.previous_pack:
        old=decode_drop_pack(args.previous_pack.read_bytes())
        if old.digest!=pack.digest and (pack.revision<=old.revision or pack.published_on<old.published_on):
            raise ValueError('Changed pack needs a newer revision and a nondecreasing publication date')
        key=lambda p:{(r['monster_id'],r['item_id']) for r in p.rows}
        message('Removed pack pairs', (str(x) for x in key(old)-key(pack)))
        message('New pack pairs', (str(x) for x in key(pack)-key(old)))
    data=None
    try:
        stamp,data=catalog(args.database)
        compare_catalog(pack,data,stamp)
        if args.write_baseline:
            args.write_baseline.write_text(json.dumps(baseline(stamp,data),indent=1)+'\n')
    except (OSError,sqlite3.Error,KeyError,TypeError,ValueError) as exc:
        issues.append('Catalog check failed · '+type(exc).__name__)
    try:
        def export(kind):
            name=kind+'.json'
            return json.loads((args.wiki_dir/name).read_bytes() if args.wiki_dir else public(OPEN_DATA+name))
        result=compare_samples(pack,export('monsters'),export('items'),data)
        for key,values in result.items():
            message('Classic Maple Wiki · '+key,values)
    except (OSError,KeyError,TypeError,ValueError) as exc:
        issues.append('Observation check failed · '+type(exc).__name__)
    message('No measured chance · review after balance patches',
            (r['monster_name']+' → '+r['item_name'] for r in pack.rows if r['rate'] is None and
             not r.get('event_ends_on') and not r.get('quest')))
    for issue in issues:print(issue)
    print('Missing rows are review candidates only. No data is published.')
    return int(bool(issues))


if __name__=='__main__':
    raise SystemExit(main())
