"""Quest availability, UTC schedules and exact-name search migrations."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from price_lens.http_json import RequestToken
from price_lens.reference_availability import AvailabilityLoader, AVAILABILITY_SCHEMA
from price_lens.reference_data import ReferenceStore
from price_lens.reference_drop_pack import decode_drop_pack, PACK_FILE
from price_lens.reference_indexes import release_name, QUEST_HELPERS
from price_lens.reference_service import ReferenceService
from test_reference import documents, generation, pack_bytes


def group(**overrides):
    return dict(dict(source_name='Reviewed quest index', source_url='https://example.org/quests',
                     checked_on='2026-10-26', evidence='reference', alias='The Circulation Desk',
                     entries=[dict(id=10002, name='Jane and the Mushroom')]), **overrides)


class QuestUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'reference.sqlite'
        self.store=ReferenceStore(self.path)
        self.store.replace(*generation())

    def test_pack_alone_restores_search_aliases_and_refreshes_the_index(self):
        seed=decode_drop_pack(pack_bytes(quest_index=[group()]))
        self.store.save_drop_pack(seed)
        self.assertEqual(self.store.search('quests','circulation desk')[1],1)
        self.assertEqual(self.store.search('quests','Jane Lith')[1],1)
        with self.store.connect() as db:
            db.execute("DELETE FROM metadata WHERE key='quest_index_digest'")
            db.execute('DELETE FROM reviewed_quests')
        self.assertTrue(self.store.save_drop_pack(seed))
        self.assertFalse(self.store.save_drop_pack(seed))
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(2,quest_index=[group(alias='Book Club')])))
        self.assertEqual(self.store.search('quests','Circulation')[1],0)
        self.assertEqual(self.store.search('quests','Book Club')[1],1)
        docs=documents()
        docs['quests.json'][0].update(name='Changed identity',chain='Another chain')
        self.store.replace(*generation(docs))
        self.assertEqual(self.store.search('quests','Book Club',released=False)[1],0)
        self.assertEqual(self.store.search('quests','Another chain',released=False)[1],1)
        self.assertFalse(self.store.available('quests',10002))

    def test_legacy_search_database_reindexes_chains_without_a_download(self):
        with self.store.connect() as db:
            db.execute("UPDATE entities SET body=json_set(body,'$.chain','Mushroom Trouble') WHERE kind='quests'")
            db.execute('DROP VIEW release_evidence')
            db.execute('CREATE VIEW release_evidence AS SELECT * FROM availability')
            db.execute('DROP TABLE reviewed_quests')
        self.assertEqual(ReferenceStore(self.path).search('quests','Mushroom Trouble',released=False)[1],1)

    def test_quest_refresh_succeeds_when_monster_index_fails_and_has_own_deadline(self):
        calls=[]
        def fetch(url):
            calls.append(url)
            if url.endswith('quest-tracker/all'):
                return b'<button aria-controls="quest-10002">Jane and the Mushroom</button>'
            raise OSError('offline')
        loader=AvailabilityLoader(self.store,None,fetch)
        for _ in range(2):
            with self.assertRaises(OSError):
                loader.refresh(RequestToken())
        self.assertTrue(self.store.available('quests',10002))
        self.assertTrue(self.store.value('quest_index_checked_at'))
        self.assertFalse(self.store.value('availability_checked_at'))
        self.assertEqual(sum(url.endswith('quest-tracker/all') for url in calls),1)
        self.assertEqual(sum(url.endswith('monsters') for url in calls),2)
        docs=documents()
        docs['quests.json'][0]['level_min']=25
        self.store.replace(*generation(docs))
        with self.assertRaises(OSError):
            loader.refresh(RequestToken())
        self.assertEqual(sum(url.endswith('quest-tracker/all') for url in calls),2)

    def test_live_quest_check_independent_of_recent_catalog_success(self):
        with self.store.connect() as db:
            self.store.put_meta(db,'availability_schema',AVAILABILITY_SCHEMA)
            self.store.put_meta(db,'availability_checked_at',time.time())
        loader=AvailabilityLoader(self.store,None,lambda _: b'<html>Unavailable</html>')
        with self.assertRaises(ValueError):
            loader.refresh(RequestToken())
        self.assertIsNone(self.store.value('quest_index_checked_at'))
        loader.fetch_bytes=lambda _: b'<button aria-controls="quest-10002">Jane and the Mushroom</button>'
        loader.refresh(RequestToken())
        self.assertTrue(self.store.available('quests',10002))

    def test_scheduled_events_obey_utc_start_even_with_an_early_index_claim(self):
        name='[Event] Winter Box'
        docs=documents()
        docs['quests.json'].append(dict(id=500028,name=name,region='Event',npc_id=103))
        self.store.replace(*generation(docs))
        tomorrow=(datetime.now(timezone.utc).date()+timedelta(days=1)).isoformat()
        scheduled=group(entries=[dict(id=500028,name=name)],evidence='official',starts_on=tomorrow)
        self.store.confirm([dict(id=500028,name=name,kind='quests')],'nia-release')
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(quest_index=[scheduled])))
        self.assertFalse(self.store.available('quests',500028))
        self.assertEqual(self.store.search('quests','Winter Box')[1],0)
        self.assertEqual(self.store.next_quest_release(),tomorrow)
        with self.store.connect() as db:
            db.create_function('date',1,lambda _: tomorrow)
            self.assertTrue(db.execute("SELECT 1 FROM release_evidence WHERE kind='quests' AND id=500028").fetchone())
        service=ReferenceService(self.path)
        self.addCleanup(service.close)
        self.assertTrue(service.quest_timer.isActive())
        seen=[]
        service.updated.connect(lambda:seen.append(1))
        service._quest_release()
        self.assertFalse(seen)
        with patch.object(service.store,'next_quest_release',return_value=None):
            service.quest_deadline=time.time()-1
            service._quest_release()
        self.assertEqual(seen,[1])
        self.assertFalse(service.quest_timer.isActive())

    def test_pack_schedule_rejects_undated_evidence_non_events_and_repeated_ids(self):
        for groups in ([group(),group()], [group(starts_on='2027-01-06')],
                       [group(starts_on='2027-01-06',evidence='official')], [group(alias='\n')]):
            with self.assertRaises(ValueError):
                decode_drop_pack(pack_bytes(quest_index=groups))

    def test_bundled_data_links_current_titles_only(self):
        pack=decode_drop_pack(PACK_FILE.read_bytes())
        rows={q['id']:q for q in pack.quests}
        self.assertEqual(rows[10629]['name'],'The Girl Outside the Salon')
        self.assertEqual(rows[500028]['starts_on'],'2027-01-06')
        self.assertEqual(rows[500030]['starts_on'],'2026-12-31')
        self.assertEqual({rows[n]['alias'] for n in range(10219,10224)},{'The Circulation Desk'})
        for identity,name in QUEST_HELPERS:
            self.assertNotIn(identity,rows)
            self.assertFalse(release_name('quests',dict(id=identity,name=name),name))
