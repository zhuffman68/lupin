"""Offline checks that run on the publisher with the Python standard library."""
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import json
import tempfile
import unittest

from price_lens import database_feed as feed
from price_lens.reference_data import ReferenceStore
from scripts.collect_database import collect_samples,read_catalog,API
from collections import defaultdict


def blob(name):
    if name=='recipes.json':
        return [dict(id=1,output_item_id=1001,discipline_skill_id=1,output_count=1,req_skill_level=1,
                     craft_exp=1,meso_cost=10,discipline='test',ingredients=[dict(item_id=1001,count=1)])]
    if name=='cash_shop.json':return [dict(item_id=3000001,name='Other')]
    if name=='monsters.json':return [dict(id=2,name='Mushroom',level=4,hp=15)]
    if name=='items.json':return [dict(id=1001,name='Ore')]
    if name=='quests.json':return [dict(id=100,name='Find Ore',region='Town')]
    if name=='maps.json':return [dict(id=20,name='Town')]
    if name=='npcs.json':return [dict(id=30,name='Shopkeeper',maps=[20])]
    return [dict(id=1,name='Skill')]


def publication():
    day='2026-10-28'
    stamp=day+'T08:00:00+00:00'
    files={k:feed.encode(blob(k)) for k in feed.CORE}
    meta=dict(game='MapleStory Classic World',client_build='d'*40,schema_version=1,
              data_updated_at=stamp,files={k:dict(bytes=len(raw),sha256=feed.digest(raw),records=1) for k,raw in files.items()})
    catalog=feed.indexes(meta,files)
    group=dict(source_name='test source',source_url='https://example.org/',checked_on=day,
               evidence='reference',monster=dict(id=2,name='Mushroom'),items=[dict(id=1001,name='Ore')])
    files['pack.json']=feed.encode(dict(market=feed.WORLD,revision=1,published_on=day,
                                        schema_version=1,reports=[group],
                                        quest_index=[dict(source_name='test',source_url='https://example.org/',
                                        evidence='reference',checked_on=day,entries=[dict(id=100,name='Find Ore')])]))
    files['availability.json']=feed.encode([[kind,i,feed.binding(kind,catalog[kind][i]),'market' if kind=='items' else 'reviewed']
                                          for kind,i in [('items',1001),('monsters',2),('maps',20)]])
    files['shops.json']=feed.encode([[30,1001,20,None,feed.shop_key(catalog,30,1001,20)]])
    files['observations.json']=feed.encode([[2,1001,100,5,day,'test']])
    files['map_manifest.json']=feed.encode({'000000020':'d'*32})
    files['portals.json']=feed.encode({'000000020':[]})
    doc=dict(world=feed.WORLD,revision=1,schema=1,published=stamp,checked=stamp,catalog=meta,
             files={k:dict(bytes=len(v),sha256=feed.digest(v)) for k,v in files.items()},
             sources={k:dict(ok=True,last_good=stamp) for k in feed.SOURCES})
    return doc,files


class FeedTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store=ReferenceStore(Path(folder.name)/'test.sqlite')
        self.doc,self.files=publication()
        self.calls=[]

    def fetch(self,url):
        self.calls.append(url)
        if url==feed.BASE+'manifest.json':return feed.encode(self.doc)
        return next(raw for raw in self.files.values() if url==feed.BASE+'files/'+feed.digest(raw)+'.json')

    def update(self,name,raw):
        self.files[name]=raw
        row=self.doc['files'][name]=dict(bytes=len(raw),sha256=feed.digest(raw))
        if name in feed.CORE:self.doc['catalog']['files'][name].update(row)
        self.doc['revision']+=1

    def test_initial_then_manifest_only_and_one_new_file(self):
        self.assertTrue(feed.refresh(self.store,self.fetch,lambda:None))
        self.assertEqual(len(self.calls),15)
        self.assertTrue(self.store.available('quests',100))
        self.assertEqual(self.store.drops_for('monsters',2)[0]['rate'],5)
        self.assertIsNone(self.store.sources_for(1001)[0]['price'])
        self.calls.clear()
        self.assertFalse(feed.refresh(self.store,self.fetch,lambda:None))
        self.assertEqual(self.calls,[feed.BASE+'manifest.json'])
        self.update('quests.json',feed.encode([dict(blob('quests.json')[0],level_min=35)]))
        self.calls.clear()
        self.assertTrue(feed.refresh(self.store,self.fetch,lambda:None))
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.store.entry('quests',100)[0].level,35)

    def test_drop_review_counts_only_released_item_relationships(self):
        from scripts.collect_database import review_drop_coverage
        feed.install(self.store,self.doc,self.files)
        review=defaultdict(set)
        summary=review_drop_coverage(self.store,review)
        self.assertIn('1 have a measured item rate',summary)
        self.assertEqual(len(review['Sparse item drops']),1)
        self.assertIn('Mushroom',next(iter(review['Sparse item drops'])))

    def test_cancellation_rolls_back_whole_generation(self):
        feed.install(self.store,self.doc,self.files)
        self.update('quests.json',feed.encode([dict(blob('quests.json')[0],level_min=35)]))
        count=0
        def guard():
            nonlocal count
            count+=1
            if count==6:raise InterruptedError
        with self.assertRaises(InterruptedError):feed.install(self.store,self.doc,self.files,guard)
        self.assertIsNone(self.store.entry('quests',100)[0].level)
        self.assertEqual(self.store.value('database_feed')['revision'],1)

    def test_corruption_identity_and_rollback_fail_closed(self):
        feed.install(self.store,self.doc,self.files)
        with self.assertRaises(ValueError):feed.install(self.store,self.doc,dict(self.files,**{'items.json':b'[]'}))
        with self.assertRaises(ValueError):feed.install(self.store,dict(self.doc,world='Other'),self.files)
        self.update('availability.json',feed.encode([['items',1001,'incorrect','nia-release']]))
        with self.assertRaises(ValueError):feed.install(self.store,self.doc,self.files)
        with self.assertRaises(ValueError):feed.validate_manifest(dict(self.doc,revision=1),self.store.value('database_feed'))
        with self.assertRaises(ValueError):feed.validate_manifest(self.store.value('database_feed'),self.doc)
        self.assertTrue(self.store.available('items',1001))

    def test_no_core_download_on_unchanged_osms(self):
        meta=self.doc['catalog']
        def get(url):
            self.assertEqual(url,API+'meta.json')
            return feed.encode(meta)
        read_catalog(get,meta,self.files)

    def test_timed_out_fetch_can_reopen_last_good_store(self):
        feed.install(self.store,self.doc,self.files)
        def offline(url):raise TimeoutError()
        with self.assertRaises(TimeoutError):feed.refresh(self.store,offline,lambda:None)
        reopened=ReferenceStore(self.store.path)
        self.assertTrue(reopened.available('quests',100))
        self.assertEqual(len(reopened.drops_for('items',1001)),1)

    def test_only_reviewed_pairs_with_valid_new_measurements_update(self):
        pack=feed.decode_drop_pack(self.files['pack.json'])
        catalog=feed.indexes(self.doc['catalog'],self.files)
        review=defaultdict(set)
        drop=dict(item='ore',sample_kills=100,sample_drops=6,observed_on='2026-11-01',build='test')
        monsters=[dict(blob('monsters.json')[0],drops=[drop])]
        items=[dict(id='ore',name='Ore')]
        result=collect_samples(pack,catalog,[],monsters,items,review)
        self.assertEqual(result[0][3],6)
        drop['sample_drops']=9
        self.assertEqual(collect_samples(pack,catalog,result,monsters,items,review),result)
        self.assertTrue(review['Conflicting drop reports'])
        catalog['items'][1002]=dict(id=1002,name='Ore')
        self.assertEqual(collect_samples(pack,catalog,[],monsters,items,review),[])
        self.assertTrue(review['Variant or restricted drops'])
