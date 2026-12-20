"""Atomic reference generations, exact drop identities and offline refresh reuse."""
from concurrent.futures import CancelledError
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from price_lens.reference_data import ReferenceStore,FILES,API,drop_url,image_url
from price_lens.reference_drop_notes import DROP_NOTES_FILE
from price_lens.reference_drop_pack import PACK_FILE,PACK_URL,decode_drop_pack
from price_lens.reference_service import ReferenceService
from price_lens.http_json import RequestToken


def pack_bytes(revision=1, items=None, **fields):
    stamp=datetime.now(timezone.utc).date().isoformat()
    if items is None:items=[{'id':1001,'name':'Leaf Earrings'}]
    group=dict(monster={'id':13,'name':'Green Mushroom'},source_name='Reviewed test evidence',
        source_url='https://example.org/classic/monster/13',evidence='reference',checked_on=stamp,items=items)
    doc=dict(schema_version=1,market='Classic World',revision=revision,published_on=stamp,reports=[group])
    doc.update(fields)
    return json.dumps(doc).encode()


def acquisition_notice(item_id=5001,name='Test Cash Hat',**fields):
    stamp=datetime.now(timezone.utc).date().isoformat()
    return dict(dict(id='test-cash-crate',name='Test crate',method='cash-crate',evidence='official',checked_on=stamp,
                    source_name='Published test notice',source_url='https://example.org/classic/sale',
                    items=[dict(id=item_id,name=name)]),**fields)


def release_confirmation(**fields):
    return dict(dict(kind='items', entries=[dict(id=1432010, name='Heavenpiercer')],
                     released_on='2026-10-27', checked_on='2026-10-28', evidence='official',
                     source_name='Classic World patch notes', source_url='https://example.org/classic/patch'),
                **fields)


def documents():
    return {'items.json':[{'id':1001,'name':'Leaf Earrings','category':'Equipment','price':100,'stats':{'reqLevel':25,'incMDD':10},
                            'icon_url':'https://osmsdataexplorer.com/data/current/images/items/00001001.png'},
                           {'id':4001,'name':'Green Mushroom Cap','category':'Etc','price':3}],
        'cash_shop.json':[{'item_id':5001,'name':'Test Cash Hat','category':'Equipment','price':5500},
                          {'item_id':1001,'name':'Conflicting cash alias','price':500}, {'item_id':5002,'name':''}],
        'monsters.json':[{'id':13,'name':'Green Mushroom','level':14,'hp':233,'mp':30,'exp':26,'stats':{'PADamage':54,'PDDamage':0},
            'spawns':[{'map_id':100,'count':31},{'map_id':9999,'count':1}],
            'icon_url':'https://osmsdataexplorer.com/data/images/monsters/example.png'},
            {'id':14,'name':'Blue Mushroom','level':19,'hp':342,'exp':35,'spawns':[]}],
        'skills.json':[{'id':1300000,'name':'Spear Mastery','class_name':'Spearman','job_tier':'2nd Job','max_level':3,
            'description':'Improves spear mastery.','levels':[{'level':n,'mpCon':n,'damage':n*10} for n in (1,2,3)],
            'level_descriptions':['Rank one','Rank two','Rank three']}],
        'maps.json':[{'id':100,'name':'Mushroom Garden','region':'Victoria Island','street_name':'Henesys','mobs':[{'mob_id':13,'x':10,'y':20}]}],
        'npcs.json':[{'id':103,'name':'Jane','maps':[100],'icon_url':'https://osmsdataexplorer.com/data/current/images/npcs/0000103.png'}],
        'quests.json':[{'id':10002,'name':'Jane and the Mushroom','region':'Lith Harbor','npc_id':103,'level_min':20,
            'description':'Help Jane.','requirements':[{'type':'mob','id':13,'count':30}],
            'rewards':[{'type':'exp','value':1610},{'type':'money','value':658},{'type':'item','id':1001,'count':1}]}]}


def generation(docs=None):
    docs=documents() if docs is None else docs
    payloads={name:json.dumps(docs[name],separators=(',',':')).encode() for name in FILES}
    meta={'game':'MapleStory Classic World','schema_version':1,'client_build':'a'*40,'data_updated_at':'2026-10-26T16:46:04Z',
          'files':{name:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'records':len(docs[name])} for name,raw in payloads.items()}}
    return meta,payloads


def allow_fixture(store):
    rows=[]
    for kind in ('items','monsters','maps','quests'):
        rows.extend(dict(kind=kind,id=entry.id,name=entry.name,detail={'label':'Fixture release evidence'}) for entry in store.search(kind,limit=1000,released=False)[0])
    store.confirm(rows,'nia-release')


def report(**changes):
    return {'monster_id':'13','monster_name':'Green Mushroom','item_id':'4001','item_name':'Green Mushroom Cap',
            'category':'etc','rate':'40','kills':'100','observed':'40','minimum':'1','maximum':'1','version':'0.9.0',
            'date':'2026-10-11','page':'Green Mushroom','item_page':'Green Mushroom Cap','low':'30','high':'50',**changes}


class ReferenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.store=ReferenceStore(Path(self.folder.name)/'reference.sqlite');self.meta,self.payloads=generation();self.store.replace(self.meta,self.payloads,at=100)
        allow_fixture(self.store)

    def test_bulk_generation_preserves_stats_images_skills_and_named_cash(self):
        self.assertEqual(self.store.metadata()['counts'],{'items':3,'monsters':2,'skills':1})
        self.assertEqual(self.store.entry('items',1001)[1]['price'],100)
        self.assertFalse(self.store.entry('items',1001)[1].get('cash'))
        self.assertEqual(self.store.entry('items',5001)[1]['nx_price'],5500)
        self.assertIsNone(self.store.entry('items',5002))
        self.assertEqual(self.store.entry('skills',1300000)[1]['levels'][1]['damage'],20)
        self.assertEqual(self.store.locations(13)[0]['name'],'Mushroom Garden')
        self.assertEqual(self.store.locations(13)[0]['count'],31)

    def test_search_is_local_prefix_and_exact_id_with_safe_query_syntax(self):
        self.assertEqual([r.id for r in self.store.search('items','mush cap')[0]],[4001])
        self.assertEqual([r.id for r in self.store.search('skills','spear',category='Spearman')[0]],[1300000])
        self.assertEqual([r.id for r in self.store.search('items','1001')[0]],[1001])
        self.assertEqual(self.store.search('items','" OR * ; DROP TABLE entities --')[1],0)
        self.assertEqual(self.store.search('items',category='Cash')[1],1)

    def test_equipment_class_level_name_and_other_sort_orders_use_local_data(self):
        docs=documents();docs['items.json'] += [
            dict(id=1002,name='Axe',category='Equipment',stats={'reqLevel':40},req_classes=['Warrior']),
            dict(id=1003,name='Bow',category='Equipment',stats={'reqLevel':10},req_classes=['Bowman']),
            dict(id=1004,name='Wand',category='Equipment',stats={'reqLevel':30},req_classes=['Magician'])]
        self.store.replace(*generation(docs));allow_fixture(self.store)
        def names(order):return [e.name for e in self.store.search('items',category='Equipment',sort=order)[0]]
        self.assertEqual(names('name'),['Axe','Bow','Leaf Earrings','Wand'])
        self.assertEqual(names('level'),['Bow','Leaf Earrings','Wand','Axe'])
        self.assertEqual(names('level-desc'),list(reversed(names('level'))))
        self.assertEqual(names('class'),['Leaf Earrings','Axe','Wand','Bow'])
        self.assertEqual(self.store.search('items','Bow')[0][0].job,'Bowman')
        self.assertEqual([e.name for e in self.store.search('monsters',sort='level')[0]],['Green Mushroom','Blue Mushroom'])
        self.assertEqual([e.name for e in self.store.search('monsters',sort='name')[0]],['Blue Mushroom','Green Mushroom'])
        with self.assertRaises(ValueError):self.store.search('items',sort='SQL is not accepted')

    def test_crafting_is_not_browsable_or_openable_but_remains_in_verified_payload(self):
        docs=documents();docs['skills.json'].append(dict(id=1000,name='Mining',job_tier='Crafting',job_id=900))
        self.store.replace(*generation(docs))
        self.assertEqual(self.store.search('skills','Mining')[1],0)
        self.assertFalse(self.store.available('skills',1000));self.assertIsNotNone(self.store.entry('skills',1000))
        self.assertNotIn(9,[r['value'] for r in self.store.groups('skills','family')])

    def test_bad_hash_wrong_world_duplicates_and_bad_shapes_preserve_previous_generation(self):
        for reason in ('hash','world','duplicate','shape','date'):
            with self.subTest(reason=reason):
                docs=documents()
                if reason=='duplicate':docs['items.json'].append(docs['items.json'][0])
                if reason=='shape':docs['skills.json'][0]['levels']='not a rank list'
                meta,payloads=generation(docs)
                if reason=='hash':payloads['items.json']+=b' '
                if reason=='world':meta['game']='Original MapleStory'
                if reason=='date':meta['data_updated_at']=123
                with self.assertRaises((ValueError,TypeError)):self.store.replace(meta,payloads,at=200)
                self.assertEqual(self.store.metadata()['checked_at'],100)
                self.assertEqual(self.store.entry('items',1001)[0].name,'Leaf Earrings')

    def test_cancellation_before_commit_rolls_back_entities_and_drop_rows(self):
        self.store.save_drops([report()],at=100)
        docs=documents();docs['items.json'][0]['name']='Changed';meta,payloads=generation(docs)
        calls=[]
        def guard():
            calls.append(1)
            if len(calls)>1:raise CancelledError()
        with self.assertRaises(CancelledError):self.store.replace(meta,payloads,at=200,guard=guard)
        self.assertEqual(self.store.entry('items',1001)[0].name,'Leaf Earrings')
        self.assertEqual(len(self.store.drops_for('items',4001)),1)

    def test_drop_relationships_require_both_exact_ids_and_names_and_keep_observation_units(self):
        bad=[report(monster_id='14'),report(item_id='1001'),report(rate='NaN'),report(observed='101'),report(item_id=True),report(kills=100.5)]
        self.assertEqual(self.store.save_drops([report(),*bad]),1)
        item=self.store.drops_for('items',4001)[0];monster=self.store.drops_for('monsters',13)[0]
        self.assertEqual(item,monster);self.assertEqual(item['rate'],40);self.assertEqual(item['kills'],100)
        self.assertEqual(item['version'],'0.9.0');self.assertEqual(item['low'],30)
        with self.assertRaises(ValueError):self.store.save_drops(bad)
        self.assertEqual(len(self.store.drops_for('items',4001)),1)

    def test_meso_and_nothing_reports_are_not_fake_items_and_missing_rates_stay_unknown(self):
        rows=[report(item_id=None,item_name=None,item_page='Meso',category='meso',rate='60',minimum='20',maximum='30'),
              report(item_id=None,item_name=None,item_page='',category='nothing',rate='15'),
              report(rate=None,kills=None,observed=None)]
        self.assertEqual(self.store.save_drops(rows),3)
        self.assertEqual(len(self.store.drops_for('items',4001)),1)
        self.assertIsNone(self.store.drops_for('items',4001)[0]['rate'])

    def test_new_generation_drops_unmatched_old_relationships(self):
        self.store.save_drops([report()]);docs=documents();docs['items.json'][1]['name']='Different item'
        self.store.replace(*generation(docs))
        self.assertEqual(self.store.drops_for('monsters',13),[])
        self.assertEqual(self.store.metadata()['drop_count'],0)

    def test_personal_drop_notes_fill_both_directions_and_preserve_measured_reports(self):
        self.store.save_drops([report()])
        source='https://example.org/classic/monster/13'
        note=dict(monster_id=13,monster_name='Green Mushroom',item_id=1001,item_name='Leaf Earrings',
                  source_url=source,source_name='Reviewed public report',checked_on=date.today().isoformat())
        reports=[dict(note,rate=10),note,dict(note,item_id=4001,item_name='Green Mushroom Cap'),
                 dict(note,monster_id=14),dict(note,monster_id=14,monster_name='Blue Mushroom',source_url='file:///tmp/untrusted'),
                 dict(note,monster_id=14,monster_name='Blue Mushroom',checked_on=(date.today()+timedelta(days=2)).isoformat())]
        self.store.path.with_name(DROP_NOTES_FILE).write_text(json.dumps(dict(schema_version=1,market='Classic World',reports=reports)))
        store=ReferenceStore(self.store.path)

        row,=store.drops_for('items',1001)
        self.assertEqual((row['source'],row['source_url'],row['rate']),('local-note',source,None))
        self.assertIn(row,store.drops_for('monsters',13))
        self.assertEqual(store.drops_for('monsters',14),[])
        measured,=store.drops_for('items',4001)
        self.assertEqual((measured['source'],measured['rate']),('wiki',40))
        with store.connect() as db:db.execute("DELETE FROM availability WHERE kind='items' AND id=1001")
        self.assertEqual(store.drops_for('items',1001),[])

    def test_drop_notes_reject_other_worlds(self):
        note=dict(monster_id=13,monster_name='Green Mushroom',item_id=1001,item_name='Leaf Earrings',
                  source_url='https://example.org/monster/13',source_name='Reviewed report',checked_on=date.today().isoformat())
        self.store.path.with_name(DROP_NOTES_FILE).write_text(json.dumps(dict(schema_version=1,market='Other',reports=[note])))
        self.assertEqual(ReferenceStore(self.store.path).drops_for('items',1001),[])

    def test_drop_pack_replaces_both_directions_and_supplements_existing_rates(self):
        self.store.save_drops([report()])
        seed=decode_drop_pack(pack_bytes())
        self.assertTrue(self.store.save_drop_pack(seed))
        row,=self.store.drops_for('items',1001)
        self.assertEqual((row['source'],row['rate']),('drop-pack',None))
        self.assertIn(row,self.store.drops_for('monsters',13))
        self.assertFalse(self.store.save_drop_pack(seed,verified_at=123))
        self.assertEqual(self.store.value('drop_pack_checked_at'),123)

        replacement=decode_drop_pack(pack_bytes(2,[{'id':4001,'name':'Green Mushroom Cap'},{'id':1001,'name':'Wrong item'}]))
        self.assertTrue(self.store.save_drop_pack(replacement))
        self.assertEqual(self.store.drops_for('items',1001),[])
        measured,=self.store.drops_for('monsters',13)
        self.assertEqual((measured['item_id'],measured['source'],measured['rate']),(4001,'wiki',40))
        self.assertEqual(ReferenceStore(self.store.path).value('drop_pack')['revision'],2)

    def test_malformed_or_unrelated_pack_leaves_last_good_data(self):
        seed=decode_drop_pack(pack_bytes(2))
        self.store.save_drop_pack(seed,verified_at=123)
        with self.assertRaises(ValueError):decode_drop_pack(pack_bytes(market='Other World'))
        with self.assertRaises(ValueError):decode_drop_pack(pack_bytes(items=[{'id':1001,'name':'Leaf Earrings'}]*2))
        invalid=(pack_bytes(1),pack_bytes(2)+b'\n',pack_bytes(3,[{'id':1001,'name':'Wrong item'}]),
                 pack_bytes(3,[{'id':5001,'name':'Test Cash Hat'}]))
        for payload in invalid:
            with self.subTest(payload=payload),self.assertRaises(ValueError):
                self.store.save_drop_pack(decode_drop_pack(payload),verified_at=456)
        guard=iter([None,CancelledError()])
        def cancelled():
            if error:=next(guard):raise error
        with self.assertRaises(CancelledError):self.store.save_drop_pack(decode_drop_pack(pack_bytes(3)),guard=cancelled)
        self.assertEqual(self.store.value('drop_pack')['revision'],2)
        self.assertEqual(self.store.value('drop_pack_checked_at'),123)
        self.assertEqual(len(self.store.drops_for('items',1001)),1)

    def test_only_positive_layered_evidence_adds_release_evidence(self):
        with self.store.connect() as db:db.execute("DELETE FROM availability WHERE (kind='items' AND id=1001) OR (kind='monsters' AND id=13)")
        self.store.save_drop_pack(decode_drop_pack(pack_bytes()))
        self.assertEqual(self.store.drops_for('monsters',13),[])
        official=json.loads(pack_bytes(2));official['reports'][0]['evidence']='official'
        self.store.save_drop_pack(decode_drop_pack(json.dumps(official).encode()))
        self.assertTrue(self.store.available('monsters',13))
        self.assertTrue(self.store.available('items',1001))
        self.assertEqual(len(self.store.drops_for('items',1001)),1)
        firsthand=json.loads(pack_bytes(3));firsthand['reports'][0]['evidence']='firsthand'
        self.store.save_drop_pack(decode_drop_pack(json.dumps(firsthand).encode()))
        self.assertTrue(self.store.available('monsters',13))
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(4)))
        self.assertFalse(self.store.available('monsters',13))
        self.assertEqual(self.store.drops_for('items',1001),[])

    def test_release_confirmations_require_a_matching_name_and_post_patch_catalog(self):
        docs = documents()
        docs['items.json'].extend([dict(id=1432010, name='Heavenpiercer', category='Equipment'),
                                   dict(id=1432011, name='Different Spear', category='Equipment')])
        meta, payloads = generation(docs)
        self.store.replace(meta, payloads)
        group = release_confirmation(entries=[dict(id=1432010, name='Heavenpiercer'),
                                              dict(id=1432011, name='Unverified spear')])
        pack = decode_drop_pack(pack_bytes(releases=[group]))
        self.store.save_drop_pack(pack)
        self.assertFalse(self.store.available('items',1432010))

        self.store.replace(dict(meta, data_updated_at='2026-10-27T19:00:00Z'), payloads)
        self.assertEqual(self.store.search('items','Heavenpiercer')[1],1)
        self.assertEqual(self.store.catalog().resolve('Heavenpiercer').game_id,1432010)
        self.assertFalse(self.store.available('items',1432011))
        self.assertEqual(self.store.sources_for(1432010),[])
        self.assertEqual(self.store.drops_for('items',1432010),[])

        # An older client can save this same revision before recognizing release-only groups.
        with self.store.connect() as db:
            db.execute("DELETE FROM metadata WHERE key='drop_pack_releases'")
            db.execute("DELETE FROM availability WHERE source='drop-pack' AND id=1432010")
        self.assertTrue(self.store.save_drop_pack(pack))
        self.assertTrue(self.store.available('items',1432010))
        self.assertFalse(self.store.save_drop_pack(pack))

    def test_release_confirmations_reject_future_reference_and_duplicate_claims(self):
        for groups in ([release_confirmation(released_on='2026-10-29')],
                       [release_confirmation(evidence='reference')],
                       [release_confirmation(),release_confirmation()]):
            with self.subTest(groups=groups),self.assertRaises(ValueError):
                decode_drop_pack(pack_bytes(releases=groups))

    def test_december_pack_links_firefly_earrings_without_exposing_later_events(self):
        docs = documents()
        docs['items.json'].extend([dict(id=1432010, name='Heavenpiercer', category='Equipment'),
                                   dict(id=1032024, name='Firefly Earrings', category='Equipment')])
        docs['monsters.json'].append(dict(id=800035, name='Darkwood', level=50, hp=120690))
        docs['quests.json'].append(dict(id=500028, name='[Event] Winter Box', region='Event'))
        meta, payloads = generation(docs)
        self.store.replace(dict(meta, data_updated_at='2026-12-09T19:02:58Z'), payloads)
        self.store.save_drop_pack(decode_drop_pack(PACK_FILE.read_bytes()))

        self.assertTrue(self.store.available('items',1432010))
        self.assertTrue(self.store.available('items',1032024))
        drop, = self.store.drops_for('items',1032024)
        self.assertEqual((drop['monster_id'],drop['monster_name'],drop['rate']),(800035,'Darkwood',None))
        self.assertIn(drop,self.store.drops_for('monsters',800035))
        self.assertFalse(self.store.available('quests',500028))

    def test_reviewed_box_rewards_survive_empty_provider_refresh(self):
        docs=documents()
        docs['items.json'].append(dict(id=2430000,name="Companion's Magic Box",category='Consumable'))
        self.store.replace(*generation(docs));allow_fixture(self.store)
        doc=json.loads(pack_bytes())
        group={k:v for k,v in doc['reports'][0].items() if k!='monster'}
        group.update(box=dict(id=2430000,name="Companion's Magic Box"),evidence='firsthand',context='Dated observation')
        doc['boxes']=[group]
        self.store.save_drop_pack(decode_drop_pack(json.dumps(doc).encode()))
        self.store.save_sources('box',[],item_id=1001)
        row,=self.store.sources_for(1001)
        self.assertEqual((row['id'],row['kind'],row['basis']),(2430000,'box','Dated observation'))
        self.assertEqual(len(self.store.drops_for('items',1001)),1)
        cached=dict(id=2430000,item_id=1001,item_name='Leaf Earrings',kind='box',name="Companion's Magic Box")
        self.store.save_sources('box',[cached],item_id=1001)
        self.assertEqual(self.store.sources_for(1001),[cached])
        doc['revision']=2;group['evidence']='official'
        self.store.save_drop_pack(decode_drop_pack(json.dumps(doc).encode()))
        row,=self.store.sources_for(1001)
        self.assertEqual(row['evidence'],'official')
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(3)))
        self.assertEqual(self.store.sources_for(1001),[cached])

    def test_published_acquisition_binds_the_item_and_keeps_the_two_rotations(self):
        with self.store.connect() as db:db.execute("DELETE FROM availability WHERE kind='items' AND id=5001")
        notices=[acquisition_notice(),acquisition_notice(id='second-rotation')]
        pack=decode_drop_pack(pack_bytes(reports=[],acquisitions=notices))
        self.store.save_drop_pack(pack)
        self.assertTrue(self.store.available('items',5001))
        self.assertEqual({row['id'] for row in self.store.sources_for(5001)},{'test-cash-crate','second-rotation'})
        self.assertEqual(self.store.drops_for('items',5001),[])
        with self.assertRaises(ValueError):decode_drop_pack(pack_bytes(acquisitions=[notices[0]]*2))
        with self.assertRaises(ValueError):decode_drop_pack(pack_bytes(acquisitions=[acquisition_notice(method='invalid')]))
        for invalid in (acquisition_notice(name='Renamed'),acquisition_notice(1001,'Leaf Earrings'),
                        acquisition_notice(method='shop')):
            foreign=decode_drop_pack(pack_bytes(2,reports=[],acquisitions=[invalid]))
            with self.assertRaises(ValueError):self.store.save_drop_pack(foreign)
        self.assertEqual(len(self.store.sources_for(5001)),2)

    def test_unavailable_notes_supersede_only_exact_release_index_proofs(self):
        evidence = acquisition_notice()['checked_on']
        correction = dict(source_name='Catalog correction', source_url='https://example.org/classic/region',
                          checked_on=evidence, evidence='reference', context='Area is unavailable',
                          items=[dict(id=1001, name='Leaf Earrings'), dict(id=4001, name='Different name')])
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(unavailable=[correction])))
        self.assertFalse(self.store.available('items', 1001))
        self.assertTrue(self.store.available('items', 4001))
        self.assertEqual(self.store.search('items', 'Leaf')[1], 0)
        self.assertEqual(self.store.drops_for('monsters', 13), [])
        proof = dict(kind='items', id=1001, name='Leaf Earrings')
        self.store.confirm([proof], 'market')
        self.assertTrue(self.store.available('items', 1001))
        self.assertEqual(len(self.store.drops_for('monsters', 13)), 1)
        with self.store.connect() as db:
            db.execute("DELETE FROM availability WHERE kind='items' AND source='market'")
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(2)))
        self.assertTrue(self.store.available('items', 1001))
        with self.assertRaises(ValueError):
            decode_drop_pack(pack_bytes(3, unavailable=[{**correction, 'context': ''}]))

    def test_workbook_import_joins_game_ids_and_does_not_mix_monster_variants(self):
        from xml.sax.saxutils import escape
        from zipfile import ZipFile
        from price_lens.reference_workbook import import_reports

        def sheet(rows):
            table = []
            for values, formula in rows:
                cells = [f'<c><is><t>{escape(value)}</t></is></c>' for value in values]
                if formula:
                    cells.append(f'<c><f>{escape(formula)}</f><v>Open</v></c>')
                table.append('<row>'+''.join(cells)+'</row>')
            return ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<sheetData>'+''.join(table)+'</sheetData></worksheet>')

        stamp = date.today().isoformat()
        overview = [(['Monsters by level'], ''), ([f'as of {stamp} · Classic World'], ''),
                    (['Monster', 'Level', 'HP', 'EXP'], ''),
                    (['Green Mushroom','14','233','26'], 'HYPERLINK("https://gms-hub.com/en/monsters/13/","Open")'),
                    (['Blue Mushroom','19','999','34'], 'HYPERLINK("https://gms-hub.com/en/monsters/14/","Open")')]
        drops = [(['Who drops what'], ''), (['Player reports'], ''),
                 (['Item', 'Type', 'Monsters', 'Monsters (level)', 'Lowest level'], ''),
                 (['Leaf Earrings','Equip','2','Green Mushroom Lv.14, Blue Mushroom Lv.19','14'],
                  'HYPERLINK("https://gms-hub.com/en/items/1001-leaf-earrings/","Item")'),
                 (['Wrong name','Etc','1','Green Mushroom Lv.14','14'],
                  'HYPERLINK("https://gms-hub.com/en/items/4001-green-mushroom-cap/","Item")')]
        workbook = self.store.path.with_suffix('.xlsx')
        with ZipFile(workbook, 'w') as archive:
            archive.writestr('xl/worksheets/sheet1.xml', sheet(overview))
            archive.writestr('xl/worksheets/sheet3.xml', sheet(drops))
        report, = import_reports(workbook, self.store.path)
        self.assertEqual((report['monster_id'], report['item_id']), (13, 1001))
        self.assertEqual(report['source_url'], 'https://gms-hub.com/en/monsters/13/')

    def test_media_urls_are_public_dataset_images_only(self):
        good='https://osmsdataexplorer.com/data/images/monsters/a.webp';self.assertEqual(image_url(good),good)
        for url in ('file:///tmp/test.png','https://example.com/a.png','https://osmsdataexplorer.com@evil.test/data/a.png',
                    'https://osmsdataexplorer.com/data/a.png?credential=x','https://osmsdataexplorer.com/private/a.png'):
            self.assertEqual(image_url(url),'')


class ReferenceRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup);self.meta,self.payloads=generation();self.calls=[]
        original=ReferenceStore.replace
        def fixture(store,*args,**kwargs):
            original(store,*args,**kwargs)
            allow_fixture(store)
        self.enterContext(patch.object(ReferenceStore,'replace',fixture))
        def fetch_json(url):
            self.calls.append(url)
            if url==API+'meta.json':return deepcopy(self.meta)
            return {'cargoquery':[{'title':report()}]}
        def fetch_bytes(url):
            self.calls.append(url)
            if url==PACK_URL:return pack_bytes()
            if url.endswith('/npc-shops'):
                return b'<div><a href="/msclassic/npcs/103">Jane</a>Launch prices<table><tr><td><img src="/msclassic/api/assets/icons/1001"></td><td><a href="/msclassic/item-db/991">Leaf Earrings</a></td><td>2,000 mesos</td></tr></table></div>'
            return self.payloads[url.rsplit('/',1)[1]]
        self.service=ReferenceService(Path(self.folder.name)/'reference.sqlite',fetch_bytes=fetch_bytes,fetch_json=fetch_json,shared_feed=False)
        self.addCleanup(self.service.close)

    def test_initial_download_then_only_manifest_until_a_file_or_report_interval_changes(self):
        s=self.service;self.assertEqual(s.refresh(RequestToken(),False),{})
        self.assertEqual(self.calls.count(PACK_URL),1)
        self.assertEqual(sum(url.startswith(API) and not url.endswith('meta.json') for url in self.calls),len(FILES))
        self.calls.clear();self.assertEqual(s.refresh(RequestToken(),False),{});self.assertEqual(self.calls,[API+'meta.json'])
        docs=documents();docs['items.json'][0]['price']=101;self.meta,self.payloads=generation(docs)
        self.calls.clear();s.refresh(RequestToken(),False)
        self.assertEqual(self.calls,[API+'meta.json',API+'items.json'])
        self.assertEqual(s.store.entry('items',1001)[1]['price'],101)

    def test_drop_pack_offline_seed_and_independent_manual_refresh(self):
        s=self.service
        seed=s.store.path.with_name('test-pack.json');seed.write_bytes(pack_bytes())
        fetch=s.fetch_bytes
        remote=None
        def fetch_bytes(url):
            if url!=PACK_URL:return fetch(url)
            self.calls.append(url)
            if remote is None:raise OSError('offline')
            return remote
        s.fetch_bytes=fetch_bytes
        with patch('price_lens.reference_service.PACK_FILE',seed):
            self.assertIn('drop_pack',s.refresh(RequestToken(),False))
            self.assertEqual(s.store.value('drop_pack')['revision'],1)
            self.assertIsNone(s.store.value('drop_pack_checked_at'))
            self.assertEqual(len(s.store.drops_for('items',1001)),1)
            self.calls.clear();remote=pack_bytes(2)
            self.assertIn('drop_pack',s.refresh(RequestToken(),False))
            self.assertEqual(self.calls,[API+'meta.json'])
            self.calls.clear()
            self.assertEqual(s.refresh(RequestToken(),False,check_drop_pack=True),{})
            self.assertEqual(self.calls,[API+'meta.json',PACK_URL])
            self.assertEqual(s.store.value('drop_pack')['revision'],2)
            self.assertGreater(s.store.value('drop_pack_checked_at'),0)

            remote=b'{"market":"Classic World"';self.calls.clear()
            self.assertIn('drop_pack',s.refresh(RequestToken(),False,check_drop_pack=True))
            self.assertEqual(self.calls,[API+'meta.json',PACK_URL])
            self.assertEqual(s.store.value('drop_pack')['revision'],2)

    def test_older_remote_pack_keeps_the_newer_bundled_revision(self):
        s = self.service
        seed = s.store.path.with_name('test-pack.json')
        seed.write_bytes(pack_bytes(4))
        with patch('price_lens.reference_service.PACK_FILE',seed):
            self.assertNotIn('drop_pack',s.refresh(RequestToken(),False,check_drop_pack=True))
        self.assertEqual(s.store.value('drop_pack')['revision'],4)
        self.assertEqual(len(s.store.drops_for('items',1001)),1)

    def test_bootstrap_and_forced_refresh_only_request_approved_exports(self):
        from price_lens.source_policy import provider
        self.service.refresh(RequestToken(),False)
        self.service.refresh(RequestToken(),True)
        self.assertTrue(all(provider(url) in ('github','osms') for url in self.calls))
        self.assertFalse(self.service.extra.enabled)
        self.assertFalse(self.service.sources.enabled)
        self.assertFalse(any('meowdb' in url for url in self.calls))

    def test_failed_core_refresh_preserves_search_and_valid_drop_reports(self):
        s=self.service;s.refresh(RequestToken(),False);s.store.save_drops([report()]);s.fetch_json=lambda url:{'schema_version':9}
        self.assertIn('core',s.refresh(RequestToken(),False));self.assertEqual(s.store.search('items','leaf')[1],1)
        self.assertEqual(len(s.store.drops_for('items',4001)),1)

    def test_cancelled_refresh_cannot_publish_or_commit(self):
        token=RequestToken();token.cancel()
        with self.assertRaises(CancelledError):self.service.refresh(token,False)
        self.assertEqual(self.service.store.metadata(),{})

    def test_worker_completion_reaches_the_qt_owner_and_coalesces_overlapping_updates(self):
        finished=[];self.service.updated.connect(lambda:finished.append(threading.get_ident()))
        self.service.start();self.service.start(True)
        deadline=time.monotonic()+3
        while self.service.busy and time.monotonic()<deadline:
            QTest.qWait(10)
            # Give the Python worker a scheduling point as well as pumping Qt.
            # Tight QTest-only waits can starve it under the Windows runtime.
            time.sleep(.001)
        self.assertEqual(finished,[threading.get_ident()]);self.assertFalse(self.service.busy)
        self.assertEqual(self.calls.count(API+'meta.json'),1)
        self.assertEqual(self.service.timer.interval(),6*60*60*1000)

    def test_closing_inflight_update_discards_late_results(self):
        entered=threading.Event();release=threading.Event();finished=[]
        def fetch(url):entered.set();release.wait(3);return self.meta
        self.service.fetch_json=fetch;self.service.updated.connect(lambda:finished.append(True));self.service.start()
        deadline=time.monotonic()+2
        while not entered.is_set() and time.monotonic()<deadline:QTest.qWait(5)
        self.assertTrue(entered.is_set());self.service.close();release.set();self.service.pool.shutdown(wait=True)
        self.app.processEvents();self.assertEqual(finished,[]);self.assertEqual(self.service.store.metadata(),{})
