"""Offline release, merge, importer and saved-training journal checks."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from zipfile import ZipFile
from xml.sax.saxutils import escape

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QDialog,QPushButton

from price_lens.drop_evidence import describe
from price_lens.drop_journal import journal_rows,DropJournal
from price_lens.reference_data import ReferenceStore
from price_lens.reference_drop_notes import DROP_WORKBOOK_FILE,load_local_drop_notes
from price_lens.reference_drop_pack import decode_drop_pack,PACK_FILE
from price_lens.reference_service import ReferenceService
from price_lens.reference_workbook import review_workbook,apply_workbook,fetch_workbook
from price_lens.workbook_ui import WorkbookImport
from test_reference import generation,allow_fixture,report,pack_bytes,documents


def sample_pack(**changes):
    raw=json.loads(pack_bytes())
    row=raw['reports'][0]
    row['evidence']='firsthand'
    row['samples']=[dict(dict(id=1001,kills=100,observed=3,build='v1.0',date='2026-10-10'),**changes)]
    return decode_drop_pack(json.dumps(raw).encode())


def excel(path,stamp='2026-11-30'):
    def sheet(rows):
        xml=''
        for fields,url in rows:
            cells=''.join(f'<c><is><t>{escape(value)}</t></is></c>' for value in fields)
            if url:cells+=f'<c><f>HYPERLINK("https://gms-hub.com/en/{url}","Open")</f></c>'
            xml+='<row>'+cells+'</row>'
        return '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+xml+'</sheetData></worksheet>'
    with ZipFile(path,'w') as book:
        book.writestr('xl/worksheets/sheet1.xml',sheet([(['Name'],''),(['Classic World as of '+stamp],''),
            (['Monster','Level','HP','EXP'],''),(['Green Mushroom','14','233','26'],'monsters/13/')]))
        book.writestr('xl/worksheets/sheet3.xml',sheet([(['Name'],''),(['Sources'],''),
            (['Item','Type','Monsters','Monsters (level)','Lowest level'],''),
            (['Leaf Earrings','Equip','1','Green Mushroom Lv.14','14'],'items/1001-leaf-earrings/')]))
    return path


class DropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'data.sqlite'
        self.store=ReferenceStore(self.path)
        self.store.replace(*generation())
        allow_fixture(self.store)

    def test_sample_integrity_and_no_estimated_rates(self):
        for fields in (dict(id=99),dict(kills=True),dict(observed=101),dict(observed=0),dict(date='2999-01-01')):
            with self.assertRaises(ValueError):sample_pack(**fields)
        self.store.save_drop_pack(sample_pack())
        row,=self.store.drops_for('items',1001)
        self.assertEqual(row['rate'],3)
        self.assertEqual(row,self.store.drops_for('monsters',13)[0])
        self.assertIn('2026-10',describe(row,'2026-12-18')[1])

    def test_all_sources_survive_and_votes_never_change_rate(self):
        self.store.save_drop_pack(sample_pack())
        self.store.save_drops([report(item_id=1001,item_name='Leaf Earrings')])
        raw=dict(source='meow',category='equip',monster_id=13,monster_name='Green Mushroom',
                 item_id=1001,item_name='Leaf Earrings',downvotes=1,upvotes=2,source_url='https://example.org')
        for group,key in [('items',1001),('monsters',13)]:
            self.store.save_community(group,key,[dict(raw,source_url=raw['source_url']+'/'+group)],{})
        row,=self.store.drops_for('items',1001)
        self.assertEqual(row['rate'],40)
        self.assertEqual(len(row['supporting']),3)
        grade,label,tip=describe(row,'2026-12-18')
        self.assertEqual(grade,'Observed')
        for text in ('v1.0','0.9.0','40 / 100','3 / 100','/items','/monsters'):
            self.assertIn(text,tip)

    def test_current_pack_has_measured_samples_and_catalysts(self):
        pack=decode_drop_pack(PACK_FILE.read_bytes())
        self.assertGreaterEqual(sum(r['rate'] is not None for r in pack.rows),99)
        self.assertTrue(set(range(4130000,4130004))<={r['item_id'] for r in pack.rows if r['monster_id']==800035})

    def test_review_keeps_old_file_until_approved_and_refuses_stale_overwrite(self):
        path=excel(self.path.with_suffix('.xlsx'))
        review=review_workbook(path,self.path)
        self.assertEqual(len(review.added),1)
        self.assertFalse(review.destination.exists())
        apply_workbook(review)
        before=review.destination.read_bytes()
        with self.assertRaises(ValueError):apply_workbook(review)
        with self.assertRaises(ValueError):review_workbook(excel(path,'2026-11-29'),self.path)
        with self.assertRaises(ValueError):fetch_workbook(self.path,lambda url:b'<html>offline</html>')
        self.assertEqual(review.destination.read_bytes(),before)
        self.store.local_drop_notes=load_local_drop_notes(self.path)
        row,=self.store.drops_for('items',1001)
        self.assertEqual(row['origin'],'workbook')
        self.assertEqual(describe(row,'2026-12-18')[0],'Reported')

    def test_optional_daily_download_requires_review_and_updates_open_store(self):
        service=ReferenceService(self.path)
        self.addCleanup(service.close)
        parent=QDialog()
        self.addCleanup(parent.deleteLater)
        settings=QSettings(str(self.path.with_suffix('.ini')),QSettings.Format.IniFormat)
        panel=WorkbookImport(parent,service,lambda _:None,settings,QPushButton(parent))
        self.addCleanup(panel.job.close)
        self.assertFalse(panel.auto.isChecked())
        book=excel(self.path.with_suffix('.xlsx'))
        with patch('price_lens.workbook_ui.get_bytes',return_value=book.read_bytes()) as download:
            panel.auto.setChecked(True)
            self.wait_for(lambda:panel.review is not None)
            self.assertFalse(self.path.with_name(DROP_WORKBOOK_FILE).exists())
            self.assertEqual(service.store.drops_for('items',1001),[])
            QTimer.singleShot(20,lambda: QApplication.activeModalWidget().accept())
            panel.show_review()
            self.wait_for(lambda:not panel.busy)
            self.assertEqual(len(service.store.drops_for('items',1001)),1)
            self.assertEqual(len(service.store.drops_for('monsters',13)),1)
            self.assertEqual(download.call_count,1)
            self.assertTrue(panel.timer.isActive())

    def wait_for(self,predicate):
        end=time.monotonic()+4
        while not predicate() and time.monotonic()<end:QTest.qWait(10)
        self.assertTrue(predicate())

    def test_personal_journal_never_promotes_a_map_observation(self):
        docs=documents()
        docs['items.json'].append(dict(id=4000001,name='Shell',category='Etc'))
        self.store.replace(*generation(docs))
        allow_fixture(self.store)
        run=dict(meso_basis='pickups',started=1,map_name='Henesys: Mushroom Garden',
                 items_picked_up=[dict(name='Shell',category='etc',quantity=3)])
        fake=SimpleNamespace(rows=lambda:[run,run,dict(run,meso_basis='wallet')])
        row,=journal_rows(fake,self.store)
        self.assertEqual((row.quantity,row.runs,row.candidate),(6,2,'Possible · Green Mushroom'))
        docs['maps.json'][0]['mobs'].append(dict(mob_id=14,x=5,y=6))
        self.store.replace(*generation(docs))
        allow_fixture(self.store)
        self.assertEqual(journal_rows(fake,self.store)[0].candidate,'Mixed spawns')
        self.assertFalse(self.store.drops_for('items',4000001))
        dialog=DropJournal(None)
        self.addCleanup(dialog.deleteLater)
        self.addCleanup(dialog.job.close)
        dialog.present(fake,self.store)
        self.wait_for(lambda:dialog.proxy.rowCount()==1)
        dialog.query.setText('Other')
        self.assertEqual(dialog.proxy.rowCount(),0)
        dialog.reject()

    def test_mixed_journal_lists_existing_evidence_only(self):
        docs=documents()
        docs['items.json'].append(dict(id=4000001,name='Shell',category='Etc'))
        docs['maps.json'][0]['mobs'].append(dict(mob_id=14,x=40,y=40))
        self.store.replace(*generation(docs))
        allow_fixture(self.store)
        self.store.save_drop_pack(decode_drop_pack(pack_bytes(items=[{'id':4000001,'name':'Shell'}])))
        run=dict(meso_basis='pickups',started=1,map_name='Mushroom Garden',
                 items_picked_up=[dict(name='Shell',category='etc',quantity=1)])
        row,=journal_rows(SimpleNamespace(rows=lambda:[run]),self.store)
        self.assertEqual(row.candidate,'Listed · Green Mushroom')
        self.assertFalse(self.store.drops_for('monsters',14))

    def test_pack_rehydrates_samples_ignored_by_prior_client(self):
        pack=sample_pack()
        self.store.save_drop_pack(pack)
        with self.store.connect() as db:
            db.execute("UPDATE metadata SET value=json_remove(value,'$.samples_v1') WHERE key='drop_pack'")
            db.execute("UPDATE reviewed_drops SET body=json_remove(body,'$.rate','$.kills','$.observed')")
        self.assertTrue(self.store.save_drop_pack(pack))
        self.assertEqual(self.store.drops_for('items',1001)[0]['rate'],3)
        self.assertFalse(self.store.save_drop_pack(pack))
