import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
import zlib

from server.research_server import ResearchServer
from server.stores.catalog import NativeStoreCatalog, SWAGS_PAGE, SHOES_PAGE
from tools.scripts.profile_sync_fixture import qword
from tools.scripts.response_fixture import inspect_response_fixture


def request(page=SWAGS_PAGE, account=42):
    query = page.encode('utf-16be') + b'\xa5\xa5'
    return (qword(0xD5E5F21D, account) + struct.pack('>IIII', 0x6149DF8B, 0x6314DB26, 1, 0)
            + struct.pack('>IIII', 0x952EF509, 0x7A4D534C, 0, len(query)) + bytes(16) + query)


def item(identity=123):
    return {'item_id': identity, '_item_id': identity, '_type': 'STORE', 'price': 0,
            'cname': 'synthetic_shirt', 'tag_crcs': [456]}


class NativeCatalogTests(unittest.TestCase):
    def test_opt_in_shoe_page_only_returns_explicitly_tagged_items(self):
        def decoded(response):
            raw = gzip.decompress(response)
            records = inspect_response_fixture(response)['records']
            blob = next(r for r in records if r['field_id'] == 'a6b5b9f8')
            start = blob['payload_offset']
            return json.loads(zlib.decompress(raw[start:start+blob['payload_bytes']])[:-1])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'catalog.json'
            shoe = dict(item(124), cname='synthetic_sneaker',
                        tag_crcs=[zlib.crc32(SHOES_PAGE.encode('ascii'))])
            path.write_text(json.dumps([item(), shoe]))
            catalog = NativeStoreCatalog(path, shoe_store=True)
            self.assertEqual(decoded(catalog.response(request(SHOES_PAGE))), [shoe])
            self.assertEqual(decoded(catalog.response(request(SWAGS_PAGE))), [item(), shoe])
            self.assertEqual(dict(catalog.prices), {123: 0, 124: 0})
            with self.assertRaises(ValueError):
                catalog.response(request('PAGE:UNKNOWN_STORE'))
            path.write_text(json.dumps([item()]))
            with self.assertRaises(ValueError):
                NativeStoreCatalog(path, shoe_store=True)

    def test_shoe_catalog_is_explicit_and_isolated_from_swags(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shoes.json'
            path.write_text(json.dumps([dict(item(), cname='synthetic_sneaker')]))
            shoes = NativeStoreCatalog(path, page=SHOES_PAGE)
            self.assertEqual(shoes.response(request(SHOES_PAGE)),
                             shoes.response(gzip.compress(request(SHOES_PAGE))))
            with self.assertRaises(ValueError):
                shoes.response(request(SWAGS_PAGE))
            with self.assertRaises(ValueError):
                NativeStoreCatalog(path, page='PAGE:UNKNOWN_STORE')

    def test_native_section_has_exact_expanded_length_and_zlib_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json';path.write_text(json.dumps([item()]))
            catalog=NativeStoreCatalog(path)
            response=catalog.response(request())
            self.assertEqual(response,catalog.response(gzip.compress(request())))
            raw=gzip.decompress(response);report=inspect_response_fixture(response)
            by_id={r['field_id']:r for r in report['records']}
            self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x504521A8)
            declared=struct.unpack_from('>Q',raw,by_id['bf8684dd']['offset']+8)[0]
            blob=by_id['a6b5b9f8'];at=blob['payload_offset']
            expanded=zlib.decompress(raw[at:at+blob['payload_bytes']])
            self.assertEqual(len(expanded),declared)
            self.assertEqual(expanded[-1:],b'\0')
            self.assertEqual(json.loads(expanded[:-1]),[item()])
            for body in (request(account=0),request('PAGE:TKWORLD_FOOT_LOCKER'),request()+bytes(16),
                         gzip.compress(bytes(65537)),b'invalid'):
                with self.assertRaises(ValueError):catalog.response(body)

    def test_invalid_catalog_rejected_before_serving(self):
        cases=[[],[item(),item()], [item(0)], [dict(item(),price=-1)],
               [dict(item(),cname='../bad')], [dict(item(),tag_crcs=[True])],
               [dict(item(),_item_id=True)], [dict(item(),unknown='secret')]]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json'
            for content in cases:
                path.write_text(json.dumps(content))
                with self.subTest(content=content),self.assertRaises(ValueError):NativeStoreCatalog(path)

    def test_http_read_only_catalog_and_negative_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'catalog.json';path.write_text(json.dumps([item()]))
            server=ResearchServer(0,profile_store=root/'profile',store_probe=True,store_catalog_path=path)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def post(route,body):
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                try:
                    conn.request('POST',route,body);response=conn.getresponse()
                    self.assertEqual(response.status,200);return gzip.decompress(response.read())
                finally:conn.close()
            try:
                for _ in range(2):
                    raw=post('/research/store-catalog-probe',request())
                    self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x504521A8)
                raw=post('/research/store-catalog-probe',request('unsupported'))
                self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x0BADC0DE)
                raw=post('/research/store-inventory-probe',request())
                self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x0BADC0DE)
                self.assertEqual(server.store_catalog_responses,2)
                self.assertEqual(server.upload_commits,0)
                self.assertFalse((root/'profile'/'current').exists())
                self.assertIsNone(server.reward_ledger)
            finally:server.shutdown();server.server_close();thread.join(5)

    def test_catalog_requires_explicit_routing_and_storage(self):
        with self.assertRaises(ValueError):ResearchServer(0,store_catalog_path='unused')


class NBACatalogTests(unittest.TestCase):
    def test_nba_page_is_opt_in_and_filters_other_store_items(self):
        from server.stores.catalog import NBA_PAGE
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json'
            nba=dict(item(125),cname='synthetic_team_hoodie',tag_crcs=[zlib.crc32(NBA_PAGE.encode())])
            path.write_text(json.dumps([item(),nba]))
            with self.assertRaises(ValueError):NativeStoreCatalog(path).response(request(NBA_PAGE))
            response=NativeStoreCatalog(path,nba_store=True).response(request(NBA_PAGE))
            raw=gzip.decompress(response);report=inspect_response_fixture(response)
            blob=next(r for r in report['records'] if r['field_id']=='a6b5b9f8')
            self.assertEqual(json.loads(zlib.decompress(raw[blob['payload_offset']:])[:-1]),[nba])
