"""Read Lupin's public data branch. Nothing in the feed is executable."""
from datetime import date, datetime, timezone
import hashlib
import json
import re
import time

from .domain import WORLD
from .reference_data import FILES, _rows, validate_meta, excluded
from .reference_drop_pack import decode_drop_pack
from .reference_recipes import verified_recipes

BASE = 'https://raw.githubusercontent.com/zhuffman68/lupin/database-data/'
INTERVAL = 6 * 3600
CORE = (*FILES, 'recipes.json')
EXTRA = ('pack.json', 'availability.json', 'shops.json', 'observations.json', 'portals.json', 'map_manifest.json')
SOURCES = ('catalog','pack','market','quests','items','monsters','maps','shops','observations','portals')
MAX_BYTES = 8 * 1024 * 1024


def encode(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def binding(kind,row):
    # Never reuse a monster's evidence for a different encounter variant.
    fields=[kind,row['id'],row['name']]
    if kind=='monsters':
        fields.extend((row['level'],row['hp']))
    return digest(encode(fields))


def timestamp(value):
    if not isinstance(value,str):raise ValueError('Missing date')
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.tzinfo is None or t.timestamp()>time.time()+300:
        raise ValueError('Invalid UTC timestamp')
    return t.timestamp()


def validate_manifest(doc, previous=None):
    if (not isinstance(doc,dict) or type(doc.get('schema')) is not int or doc.get('schema')!=1 or doc.get('world')!=WORLD
            or type(doc.get('revision')) is not int or doc['revision']<1):
        raise ValueError('Invalid database feed')
    meta=validate_meta(doc['catalog'])
    timestamp(meta['data_updated_at'])
    checked=timestamp(doc['checked'])
    if timestamp(doc['published'])>checked:
        raise ValueError('Database publication has not been checked')
    files=doc['files']
    if not isinstance(files,dict) or set(files)!=set(CORE+EXTRA):
        raise ValueError('Incomplete database feed')
    for name,entry in files.items():
        if (type(entry['bytes']) is not int or not 0<entry['bytes']<=MAX_BYTES
                or not re.fullmatch('[a-f0-9]{64}',entry['sha256'])):
            raise ValueError('Invalid file descriptor')
        if name in CORE and any(entry[k]!=meta['files'][name][k] for k in ('bytes','sha256')):
            raise ValueError('Catalog descriptor mismatch')
    if set(doc['sources'])!=set(SOURCES):
        raise ValueError('Missing source health')
    for status in doc['sources'].values():
        if (type(status['ok']) is not bool or (status['ok'] and not status['last_good'])
                or (status['last_good'] is not None and timestamp(status['last_good'])>checked)):
            raise ValueError('Invalid source health')
    if previous:
        if doc['revision']<previous['revision'] or checked<timestamp(previous['checked']):
            raise ValueError('Older database feed')
        if doc['revision']==previous['revision'] and any(doc[k]!=previous[k] for k in ('files','catalog','published')):
            raise ValueError('Changed revision')
    return doc


def verified(entry,raw):
    return isinstance(raw,bytes) and len(raw)==entry['bytes'] and digest(raw)==entry['sha256']


def indexes(meta,files):
    result={}
    for name in FILES:
        kind=name.removesuffix('.json')
        rows=_rows(meta,name,files[name])
        if kind=='cash_shop':
            for row in rows:
                i=row['item_id']
                result['items'].setdefault(i,dict(row,id=i,cash=True))
        else:
            result[kind]={r['id']:r for r in rows if r['name'].strip()}
    verified_recipes(meta,files['recipes.json'])
    return result


def released(catalog,proofs):
    if not isinstance(proofs,list) or len(proofs)>40000:
        raise ValueError('Invalid availability')
    for kind,i,key,source in proofs:
        if (kind not in ('items','monsters','maps','quests') or type(i) is not int
                or source not in ('market','reviewed','quest') or
                ((source in ('market','quest')) != (kind=='items')) or
                (source=='reviewed' and kind not in ('maps','monsters'))):
            raise ValueError('Invalid release identity')
        row=catalog[kind].get(i)
        if (not row or row.get('region')=='Dev' or excluded(row['name']) or binding(kind,row)!=key):
            raise ValueError('Release does not match catalog')
        yield kind,i,row['name'],source


def shop_records(catalog,shops):
    if not isinstance(shops,list) or len(shops)>20000:
        raise ValueError('Invalid shop inventory')
    for npc,item,location,amount,fingerprint in shops:
        if (any(type(n) is not int for n in (npc,item)) or amount is not None
                or (location is not None and type(location) is not int)):
            raise ValueError('Invalid shop record')
        n=catalog['npcs'][npc];i=catalog['items'][item]
        m=catalog['maps'][location] if location is not None else {}
        if (i.get('cash') or location is None or location not in n.get('maps',[])
                or fingerprint!=shop_key(catalog,npc,item,location)):
            raise ValueError('Shop identity mismatch')
        yield dict(kind='npc',id=npc,name=n['name'],item_id=item,item_name=i['name'],price=amount,
                   map_id=location,map_name=m.get('name',''),basis='Reported inventory · price unknown',
                   source_url='https://classicmaple.wiki/data/shops.json',feed=True)


def shop_key(catalog,npc,item,location):
    return digest(encode([binding('npcs',catalog['npcs'][npc]),binding('items',catalog['items'][item]),
                          binding('maps',catalog['maps'][location]) if location is not None else None]))


def samples(catalog,pack,rows):
    known={(r['monster_id'],r['item_id']):r for r in pack.rows}
    if not isinstance(rows,list) or len(rows)>20000:
        raise ValueError('Invalid sample list')
    for mid,iid,kills,count,stamp,build in rows:
        if (any(type(n) is not int for n in (mid,iid,kills,count))
                or not 0<count<=kills<=2147483647 or not isinstance(build,str) or not build.isprintable()
                or not 1<=len(build)<=80 or date.fromisoformat(stamp)>datetime.now(timezone.utc).date()):
            raise ValueError('Invalid observation')
        pair=known[mid,iid]
        if (pair['monster_name']!=catalog['monsters'][mid]['name'] or pair['item_name']!=catalog['items'][iid]['name']
                or catalog['items'][iid].get('cash') or pair.get('quest') or pair.get('event_ends_on')):
            raise ValueError('Observation identity mismatch')
        yield dict(monster_id=mid,item_id=iid,monster_name=pair['monster_name'],item_name=pair['item_name'],
                   category='item',observed=count,kills=kills,date=stamp,build=build,rate=count*100/kills,
                   source='wiki-export',source_name='Classic Maple Wiki · public observations',
                   source_url='https://classicmaple.wiki/contributing/#open-data',evidence='firsthand')


def geometry(rows,renders):
    if not isinstance(rows,dict) or not isinstance(renders,dict) or not 0<len(rows)<=2000 or not 0<len(renders)<=2000:
        raise ValueError('Invalid portal export')
    if any(not re.fullmatch('[0-9]{9}',k) or not isinstance(v,list) or len(v)>1000 or
           any(not isinstance(point,dict) for point in v) for k,v in rows.items()):
        raise ValueError('Invalid portal list')
    if any(not re.fullmatch('[0-9]{9}',k) or not re.fullmatch('[a-f0-9]{32}',v) for k,v in renders.items()):
        raise ValueError('Invalid render list')
    return dict(rows=rows,renders=renders)


def install(store,doc,files,guard=lambda:None,*,repair=False):
    """Validate everything before one rollback-safe SQLite transaction."""
    previous=store.value('database_feed')
    validate_manifest(doc,previous)
    if not all(verified(entry,files[name]) for name,entry in doc['files'].items()):
        raise ValueError('Invalid database download')
    now=time.time()
    meta=doc['catalog']
    prior=store.value('manifest')
    if prior and timestamp(prior['data_updated_at'])>timestamp(meta['data_updated_at']):
        raise ValueError('Older catalog')
    changed=repair or not previous or previous['revision']!=doc['revision'] or prior!=meta
    guard()
    if changed:
        catalog=indexes(meta,files)
        pack=decode_drop_pack(files['pack.json'])
        proofs=list(released(catalog,json.loads(files['availability.json'])))
        shops=list(shop_records(catalog,json.loads(files['shops.json'])))
        drops=list(samples(catalog,pack,json.loads(files['observations.json'])))
        portals=geometry(json.loads(files['portals.json']),json.loads(files['map_manifest.json']))
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute("SELECT value FROM metadata WHERE key='database_feed'").fetchone()
        if existing:
            validate_manifest(doc,json.loads(existing[0]))
        if changed:
            if repair or prior!=meta or not previous:
                store.replace(meta,{k:files[k] for k in CORE},now,guard,connection=db)
            store.save_drop_pack(pack,verified_at=now,guard=guard,connection=db)
            db.executemany('INSERT OR REPLACE INTO files VALUES(?,?,?)',
                           [('feed/'+k,digest(files[k]),files[k]) for k in EXTRA])
            evidence={
                'market':('Observed in the Classic World market','https://meso.watch/'),
                'quest':('Quest grant','https://osmsdataexplorer.com/data/api/v1/quests.json'),
                'reviewed':('Reviewed release','https://github.com/zhuffman68/lupin/blob/main/docs/DATABASE_UPDATES.md'),
            }
            db.execute("DELETE FROM availability WHERE source IN ('feed-quest','feed-reviewed')")
            db.executemany('INSERT OR IGNORE INTO availability VALUES(?,?,?,?,?,?,?)',
                [(kind,i,name,'market' if source=='market' else 'feed-'+source,now,now,
                  json.dumps(dict(label=evidence[source][0],url=evidence[source][1])))
                 for kind,i,name,source in proofs])
            # Only clear previous price-free open reports. Preserve existing
            # dated shop prices and personal data on an upgrade.
            db.execute("DELETE FROM item_sources WHERE kind='npc' AND json_extract(body,'$.feed')=1 AND json_extract(body,'$.price') IS NULL")
            db.executemany("INSERT OR IGNORE INTO item_sources VALUES('npc',?,?,?)",
                           [(r['item_id'],r['id'],json.dumps(r)) for r in shops])
            db.execute('DELETE FROM feed_drops')
            db.executemany('INSERT INTO feed_drops VALUES(?,?,?)',
                           [(r['monster_id'],r['item_id'],json.dumps(r)) for r in drops])
            store.put_meta(db,'map_portals',dict(portals,saved=timestamp(doc['sources']['portals']['last_good'])))
        store.put_meta(db,'database_feed',doc)
        store.put_meta(db,'feed_checked_at',now)
        if doc['sources']['catalog']['ok']:
            store.put_meta(db,'checked_at',timestamp(doc['sources']['catalog']['last_good']))
        guard()
    return changed


def refresh(store,fetch,guard):
    guard()
    raw=fetch(BASE+'manifest.json')
    if len(raw)>128*1024:
        raise ValueError('Database manifest too large')
    previous=store.value('database_feed')
    doc=validate_manifest(json.loads(raw),previous)
    files={}
    repair=False
    for name,entry in doc['files'].items():
        guard()
        sha=entry['sha256']
        data=store.payload(name if name in CORE else 'feed/'+name,sha)
        if not verified(entry,data):
            if previous and previous['files'][name]==entry:repair=True
            data=fetch(BASE+'files/'+sha+'.json')
        if not verified(entry,data):
            raise ValueError('Invalid database component')
        files[name]=data
    return install(store,doc,files,guard,repair=repair)


def describe(state,busy=False,error=''):
    """Keep package age, upstream availability and local check time distinct."""
    feed=state.get('database_feed')
    stamp=state.get('feed_checked_at') or state.get('checked_at')
    local=datetime.fromtimestamp(stamp).strftime('%b %d, %H:%M') if stamp else ''
    if not feed:
        text='Checking for updates…' if busy else 'Using saved data' if state.get('counts') else 'Waiting for database'
        if error:text+=' · check failed'
        return text+(' · '+local if local else ''),error
    heading=f"Database r{feed['revision']} · "+('Checking…' if busy else 'Checked '+local)
    statuses=feed['sources']
    def day(key):
        value=statuses[key]['last_good']
        return datetime.fromisoformat(value.replace('Z','+00:00')).strftime('%b %d') if value else 'unavailable'
    labels={'catalog':'Catalog','pack':'Reviewed data','market':'Market evidence','items':'Item index',
            'monsters':'Monsters','maps':'Maps','portals':'Portals','quests':'Quest index',
            'shops':'NPC shops','observations':'Drop observations'}
    missing=[label for k,label in labels.items() if not statuses[k]['ok']]
    pack=state['drop_pack']
    published=datetime.fromtimestamp(timestamp(feed['published'])).strftime('%b %d, %H:%M')
    rows=[heading,f"Published {published} · Drop pack r{pack['revision']}",
          f"Last checks · Quests {day('quests')} · Drops {day('observations')} · Shops {day('shops')}"]
    if error:rows.append('Update failed · using saved data')
    elif time.time()-timestamp(feed['checked'])>3*INTERVAL:rows.append('Publisher check overdue · using saved data')
    if not statuses['catalog']['ok']:rows.append('Catalog unavailable · saved game data kept')
    if missing:rows.append(f"{len(missing)} source checks unavailable · hover for details")
    details=[f"Game data {state['generation'][:10]}", "Last successful source checks (UTC)"]
    details.extend(f"{label} · {day(k)}"+(' · saved' if not statuses[k]['ok'] else '') for k,label in labels.items())
    return '\n'.join(rows),'\n'.join(details)
