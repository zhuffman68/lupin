"""Public database policy checks. The network is never used by this suite."""
from pathlib import Path
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from price_lens.source_policy import provider,SourceDisabled
from price_lens.http_json import JsonTransport
from scripts import collect_database as collector

OSMS='https://osmsdataexplorer.com/data/api/v1/'
WIKI='https://classicmaple.wiki/data/shops.json'


class SourceRules(unittest.TestCase):
    def test_unreviewed_destinations_fail_before_transport(self):
        transport=JsonTransport()
        with patch.object(transport,'_get',side_effect=AssertionError('unexpected request')):
            for u in ('https://meowdb.com/msclassic/maps/all','https://cdn.meowdb.com/icons/1.png',
                      'https://gms-hub.com/xlsx/monsters-en.xlsx','https://other.example/quests.json',
                      'https://classicmaple.wiki/data/shops.json?x=1',OSMS+'../other','http://classicmaple.wiki/data/shops.json'):
                with self.subTest(url=u),self.assertRaises(SourceDisabled):transport.get(u)

    def test_redirects_have_to_stay_with_the_provider(self):
        self.assertEqual(provider(WIKI),'classicmaple')
        for u in ('https://meowdb.com/msclassic/monsters',WIKI):
            with self.assertRaises(SourceDisabled):provider(u,'osms')
        with self.assertRaises(SourceDisabled):provider('https://release-assets.githubusercontent.com/github-production-release-asset/123/abc')
        self.assertEqual(provider('https://release-assets.githubusercontent.com/github-production-release-asset/123/abc?sig=1','github'),'github')

    def test_pause_is_shared_between_routes_and_survives_relaunch(self):
        for code in (403,429):
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'blocked.json'
                a=JsonTransport();a.persist_pauses(path)
                with patch.object(a,'_get',side_effect=HTTPError(OSMS,code,'refused',{},io.BytesIO())) as send:
                    with self.assertRaises(HTTPError) as refusal:a.get(OSMS+'items.json')
                    refusal.exception.close()
                    with self.assertRaises(SourceDisabled):a.get(OSMS+'monsters.json')
                    self.assertEqual(send.call_count,1)
                b=JsonTransport();b.persist_pauses(path)
                with patch.object(b,'_get',return_value=1):
                    with self.assertRaises(SourceDisabled):b.get(OSMS+'maps.json')
                    self.assertEqual(b.get(WIKI),1)

    def test_scheduled_runs_keep_a_provider_paused(self):
        calls=[]
        def refused(url):
            calls.append(url)
            raise HTTPError(url,429,'rate limit',{},io.BytesIO())
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(HTTPError) as refusal:collector.collect(Path(d),refused)
            refusal.exception.close()
            with self.assertRaises(SourceDisabled):collector.collect(Path(d),refused)
            self.assertEqual(len(calls),1)

    def test_no_second_request_after_a_refusal_in_the_same_job(self):
        calls=[]
        def read(url):
            calls.append(url)
            if url.startswith(OSMS):
                raise HTTPError(url,403,'refused',{},io.BytesIO())
            return b'[]'
        def simulated_run(folder,fetch):
            with self.assertRaises(HTTPError) as failure:fetch(OSMS+'items.json')
            failure.exception.close()
            with self.assertRaises(SourceDisabled):fetch(OSMS+'maps.json')
            self.assertEqual(fetch(WIKI),b'[]')
        with tempfile.TemporaryDirectory() as folder, patch.object(collector,'_collect',simulated_run):
            collector.collect(Path(folder),read)
            self.assertEqual(calls,[OSMS+'items.json',WIKI])

    def test_no_unapproved_source_in_collector(self):
        import inspect
        source=inspect.getsource(collector._collect)
        self.assertNotIn('meowdb',source)
        self.assertNotIn('AvailabilityLoader',source)
        self.assertNotIn('gms-hub',source)
