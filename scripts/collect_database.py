"""Build and smoke-test the public database branch from fixed public sources."""
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import html
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from price_lens.database_feed import (CORE, WORLD, binding, digest, encode, geometry, indexes,
                                      install, released, shop_key, shop_records, samples, timestamp,
                                      validate_manifest, verified)
from price_lens.http_json import RequestToken, get_bytes
from price_lens.market_archive import ARCHIVE_URL, decode_archive
from price_lens.reference_availability import AvailabilityLoader
from price_lens.reference_data import API, ReferenceStore, validate_meta
from price_lens.reference_drop_pack import PACK_FILE, decode_drop_pack
from price_lens.reference_indexes import QUEST_HELPERS
from price_lens.reference_shop_index import BASE, npc_shops
from price_lens.snapshot import parse_snapshot

BASELINE=ROOT/'scripts/database-baseline.json'
WIKI='https://classicmaple.wiki/data/'
MAPS='https://osmsdataexplorer.com/data/current/'
CREDITS="""# Lupin Classic World database

Automatic data-only revisions. The app validates the index and fetches changed files.
See [the review report](REVIEW.md) for unresolved changes and last successful checks.

Data from [OSMS Data Explorer](https://osmsdataexplorer.com), CC BY 4.0.
Game names, descriptions, stats and artwork belong to Nexon.
Availability and NPC shop facts from [NiaMeowDB](https://meowdb.com/msclassic/).
Observed market circulation from [MesoWatch](https://meso.watch/).
Drop observations adapted from [Classic Maple Wiki](https://classicmaple.wiki/contributing/#open-data)
and MapleClassic Wiki contributors. Curated data and adapted drop observations
are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
Per-record sources and dates are included in the reviewed pack.
"""


def collect_samples(pack,catalog,previous,monsters,items,review):
    """Only add dated measurements to previously reviewed, unambiguous pairs."""
    by_slug={r['id']:r['name'] for r in items}
    if not monsters or not items or len(by_slug)!=len(items):
        raise ValueError('Invalid open export')
    known=defaultdict(list)
    for r in pack.rows:
        known[r['monster_name'],r['item_name']].append(r)
    mob_ids=defaultdict(list)
    for r in catalog['monsters'].values():
        mob_ids[r['name'],r.get('level'),r.get('hp')].append(r['id'])
    item_ids=defaultdict(list)
    for r in catalog['items'].values():
        item_ids[r['name']].append(r['id'])
    saved={(r[0],r[1]):r for r in previous}
    proposed={}
    blocked=set()
    seen=0
    for mob in monsters:
        for sample in mob.get('drops',[]):
            if sample['item'] in ('meso','nothing'):continue
            seen+=1
            item=by_slug[sample['item']]
            key=mob['name'],item
            match=known.get(key,[])
            label=' → '.join(key)
            if len(match)!=1:
                review['Unmapped or ambiguous drops'].add(label)
                continue
            r=match[0]
            pair=r['monster_id'],r['item_id']
            if (mob_ids[mob['name'],mob.get('level'),mob.get('hp')]!=[pair[0]]
                    or item_ids[item]!=[pair[1]] or r.get('event_ends_on') or r.get('quest')):
                review['Variant or restricted drops'].add(label)
                continue
            new=[*pair,sample['sample_kills'],sample['sample_drops'],sample['observed_on'][:10],sample['build']]
            list(samples(catalog,pack,[new]))
            old=saved.get(pair) or [*pair,r.get('kills'),r.get('observed'),r.get('date',''),r.get('build')]
            if (new[4]==old[4] and new!=old) or (pair in proposed and proposed[pair]!=new):
                blocked.add(pair)
                review['Conflicting drop reports'].add(label)
            if new[4]>old[4]:
                proposed[pair]=new
    if not seen:raise ValueError('No drop reports')
    saved.update({p:r for p,r in proposed.items() if p not in blocked})
    return sorted(saved.values())


def read_catalog(fetch,prior,old):
    meta=validate_meta(json.loads(fetch(API+'meta.json')))
    timestamp(meta['data_updated_at'])
    if prior and timestamp(meta['data_updated_at'])<timestamp(prior['data_updated_at']):
        raise ValueError('Catalog rollback')
    files={}
    for name in CORE:
        spec=meta['files'][name]
        if prior and spec['records'] < prior['files'][name]['records']*.9:
            raise ValueError('Suspicious catalog contraction')
        files[name]=old[name] if verified(spec,old.get(name)) else fetch(API+name)
        if not verified(spec,files[name]):raise ValueError('Invalid OSMS content')
    indexes(meta,files)
    return meta,files


def previous(folder):
    path=folder/'manifest.json'
    if not path.exists():return None,{}
    doc=validate_manifest(json.loads(path.read_bytes()))
    files={}
    for name,spec in doc['files'].items():
        data=(folder/'files'/(spec['sha256']+'.json')).read_bytes()
        if not verified(spec,data):raise ValueError('Invalid prior data branch')
        files[name]=data
    return doc,files


def collect(folder,fetch=get_bytes):
    prior,old=previous(folder)
    now=datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    seed=json.loads(BASELINE.read_bytes())
    review=defaultdict(set)
    health={}
    def take(source,read,backup=None,baseline=None):
        last=prior['sources'][source]['last_good'] if prior else baseline
        try:
            value=read()
        except Exception as exc:
            code=getattr(exc,'code',None)
            reason=type(exc).__name__+(f' {code}' if type(code) is int else '')
            health[source]=dict(ok=False,last_good=last)
            review['Source errors'].add(f'{source} · {reason} · saved data retained')
            if backup is None:raise
            return backup
        health[source]=dict(ok=True,last_good=now)
        return value

    prior_meta=prior and prior['catalog']
    fallback=(prior_meta,{k:old[k] for k in CORE}) if prior else None
    meta,files=take('catalog',lambda:read_catalog(fetch,prior_meta,old),fallback)
    catalog=indexes(meta,files)
    if prior and meta!=prior_meta:
        before=indexes(prior_meta,old)
        for kind,rows in catalog.items():
            for i in rows.keys()|before[kind].keys():
                r=rows.get(i); previous_row=before[kind].get(i)
                if not r or not previous_row or r['name']!=previous_row['name']:
                    review['Added, removed or renamed entries'].add(f"{kind} {i} · {(r or previous_row)['name']}")
                elif kind=='monsters' and binding(kind,r)!=binding(kind,previous_row):
                    review['Changed monster stats'].add(f"{i} · {r['name']}")
    raw=PACK_FILE.read_bytes()
    pack=decode_drop_pack(raw)
    if prior:
        prev=decode_drop_pack(old['pack.json'])
        if (pack.revision<prev.revision or pack.published_on<prev.published_on or
                (pack.revision==prev.revision and pack.digest!=prev.digest)):
            raise ValueError('Reviewed pack revision conflict')
    files['pack.json']=raw
    health['pack']=dict(ok=True,last_good=now)
    reviewed={(q['id'],q['name']) for q in pack.quests}
    reviewed.update((r['id'],r['name']) for r in pack.releases if r['kind']=='quests')
    quests={(k,r['name']) for k,r in catalog['quests'].items()}
    for k,n in reviewed-quests:review['Removed or renamed quests'].add(f'{k} · {n}')
    for k,n in quests-reviewed-QUEST_HELPERS:review['Quests needing release review'].add(f'{k} · {n}')

    def keep(records,validator,label):
        result=[]
        for r in records:
            try:list(validator([r]))
            except (ValueError,TypeError,KeyError):
                review['Identity changes'].add(f'{label} · {r[0]} / {r[1]}')
                continue
            result.append(r)
        return result

    proofs=keep(json.loads(old['availability.json']) if prior else seed['proofs'],
                lambda rows:released(catalog,rows),'availability')
    def circulation():
        archive=decode_archive(fetch(ARCHIVE_URL))
        details,quotes=parse_snapshot(archive.latest)
        if time.time()-details['published_at']>48*3600:
            raise ValueError('Old market publication')
        return [['items',i,binding('items',catalog['items'][i]),'market'] for i,r in quotes.items()
                if i in catalog['items'] and catalog['items'][i]['name']==r['name']
                and not r['name'].startswith(('GM ','Test(')) and r['quote']['sample_count']>0
                and 1791309600<=(r['quote']['observed_at'] or 0)<=details['published_at']+300]
    proofs.extend(take('market',circulation,[]))
    with TemporaryDirectory() as tmp:
        store=ReferenceStore(Path(tmp)/'catalog.sqlite')
        store.replace(meta,{k:files[k] for k in CORE})
        loader=AvailabilityLoader(store,lambda url:json.loads(fetch(url)),fetch)
        token=RequestToken()
        for kind,action in [('quests',lambda:loader.release_places(token,'quests','quest-tracker/all')),
                            ('monsters',lambda:loader.refresh_monsters(token)),
                            ('maps',lambda:loader.release_places(token,'maps','maps/all')),
                            ('items',lambda:loader.refresh_items(token))]:
            def read_index():
                action()
                with store.connect() as db:
                    ids=db.execute("SELECT id FROM availability WHERE source='nia-release' AND kind=?",(kind,)).fetchall()
                if not ids:raise ValueError('No verified release matches')
                return [[kind,i,binding(kind,catalog[kind][i]),'nia-release'] for i, in ids]
            proofs.extend(take(kind,read_index,[],seed['availability_checked']))
        def read_shops():
            answer=[]
            for row in npc_shops(fetch(BASE+'npc-shops'),store):
                n,i,m=row['id'],row['item_id'],row['map_id']
                if m is not None and m not in catalog['maps']:raise ValueError('Unknown shop map')
                answer.append([n,i,m,row['price'],shop_key(catalog,n,i,m)])
            if len(answer)<.9*len(shops):raise ValueError('Incomplete shop list')
            list(shop_records(catalog,answer))
            return sorted(answer)
        shops=keep(json.loads(old['shops.json']) if prior else seed['shops'],
                   lambda rows:shop_records(catalog,rows),'shop')
        files['shops.json']=encode(take('shops',read_shops,shops,seed['shops_checked']))
    proofs=sorted(set(map(tuple,proofs)))
    files['availability.json']=encode(proofs)
    for report in pack.rows:
        if (catalog['monsters'].get(report['monster_id'],{}).get('name')!=report['monster_name']
                or catalog['items'].get(report['item_id'],{}).get('name')!=report['item_name']):
            review['Drop links needing identity review'].add(report['monster_name']+' → '+report['item_name'])
    confirmed={(k,i) for k,i,_,_ in proofs}|{(r['kind'],r['id']) for r in pack.releases}
    for mid,r in catalog['monsters'].items():
        if ('monsters',mid) in confirmed and not any(x['monster_id']==mid for x in pack.rows):
            review['Released monsters without reviewed drops'].add(f"{mid} · {r['name']}")
    def portals():
        a,b=[fetch(MAPS+n) for n in ('portals.json','map_manifest.json')]
        geometry(json.loads(a),json.loads(b))
        return a,b
    files['portals.json'],files['map_manifest.json']=take('portals',portals,
        (old['portals.json'],old['map_manifest.json']) if prior else None)
    old_samples=keep(json.loads(old.get('observations.json',b'[]')),
                     lambda rows:samples(catalog,pack,rows),'drop')
    def wiki():
        monsters,items=[json.loads(fetch(WIKI+n+'.json')) for n in ('monsters','items')]
        return collect_samples(pack,catalog,old_samples,monsters,items,review)
    files['observations.json']=encode(take('observations',wiki,old_samples))
    specs={name:dict(sha256=digest(body),bytes=len(body)) for name,body in files.items()}
    changed=not prior or specs!=prior['files'] or meta!=prior_meta
    revision=(prior['revision'] if prior else 0)+int(changed)
    doc=dict(schema=1,world=WORLD,revision=revision,checked=now,published=now if changed else prior['published'],
             catalog=meta,files=specs,sources=health)
    validate_manifest(doc,prior)
    with TemporaryDirectory() as tmp:
        store=ReferenceStore(Path(tmp)/'smoke.sqlite')
        install(store,doc,files)
        if not all(store.search(kind)[1] for kind in ('items','monsters','quests','maps','skills')):
            raise ValueError('Empty released section')
    report=[f'# Database review · revision {revision}',now,'']
    for key,status in sorted(health.items()):
        label='OK' if status['ok'] else 'Unavailable'
        report.append(f"- {key} · {label} · last successful check {status['last_good'] or 'unknown'}")
    for label,values in sorted(review.items()):
        if not values:continue
        report.extend(['',f'## {label} ({len(values)})','', '<pre>'])
        report.extend(html.escape(' '.join(line.split())[:240]) for line in sorted(values))
        report.append('</pre>')
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'files').mkdir(exist_ok=True)
    for name,body in files.items():
        path=folder/'files'/(specs[name]['sha256']+'.json')
        if not path.is_file():path.write_bytes(body)
    (folder/'README.md').write_text(CREDITS)
    (folder/'REVIEW.md').write_text('\n'.join(report)+'\n')
    temp=folder/'.manifest.tmp'
    temp.write_bytes(encode(doc))
    temp.replace(folder/'manifest.json')
    print(f"Database r{revision} · {sum(old.get(k)!=v for k,v in files.items())} changed files · {len(proofs)} release facts")
    return doc


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    collect(args.output)
