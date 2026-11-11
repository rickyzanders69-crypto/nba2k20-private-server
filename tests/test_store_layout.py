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
from server.stores.catalog import NativeStoreLayout
from tests.test_store_catalog import item
from tools.scripts.profile_sync_fixture import qword
from tools.scripts.response_fixture import inspect_response_fixture


def layout():
    return {'version':1,'SWAGS':[[[{'cell_size':'TWO_BY_ONE','store_type':'SWAG_PREMIUM_SHIRTS',
        'description':'','title':'TOP','flag':'NONE','tag':'STORE_CATEGORY:SWAG_SUITS',
        'logo_guid':'store/image/synthetic'}]]]}


def request(account=42):
    return qword(0xD5E5F21D,account)+qword(0xF821A709,0)+bytes(16)


class NativeStoreLayoutTests(unittest.TestCase):
    def test_native_footlocker_root_is_serialized_and_validated(self):
        value = layout()
        value['FOOTLOCKER'] = layout()['SWAGS']
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'layout.json'
            path.write_text(json.dumps(value))
            response = NativeStoreLayout(path).response(request())
            raw = gzip.decompress(response)
            record = next(r for r in inspect_response_fixture(response)['records']
                          if r['field_id'] == 'e1e79306')
            at = record['payload_offset']
            self.assertEqual(json.loads(zlib.decompress(raw[at:at+record['payload_bytes']])[:-1]), value)
            for bad in ([], 'invalid', [[[{'title': 'invalid'}]]]):
                value['FOOTLOCKER'] = bad
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    NativeStoreLayout(path)

    def test_native_nbastore_root_and_reject_wrong_alias(self):
        value=layout();value['NBASTORE']=layout()['SWAGS']
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'layout.json';path.write_text(json.dumps(value))
            content=NativeStoreLayout(path)
            raw=gzip.decompress(content.response(request()))
            record=next(r for r in inspect_response_fixture(content.response(request()))['records']
                        if r['field_id']=='e1e79306')
            at=record['payload_offset']
            self.assertIn('NBASTORE',json.loads(zlib.decompress(raw[at:at+record['payload_bytes']])[:-1]))
            self.assertEqual(content.page_count,2)
            value['NBA_STORE']=value.pop('NBASTORE');path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):NativeStoreLayout(path)

    def test_layout_compressed_contract_and_strict_request(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'layout.json';path.write_text(json.dumps(layout()))
            content=NativeStoreLayout(path);body=content.response(request());raw=gzip.decompress(body)
            fields={r['field_id']:r for r in inspect_response_fixture(body)['records']}
            field=fields['e1e79306'];at=field['payload_offset']
            inflated=zlib.decompress(raw[at:at+field['payload_bytes']])
            declared=struct.unpack_from('>Q',raw,fields['6cb1bd26']['offset']+8)[0]
            self.assertEqual(len(inflated),declared)
            self.assertEqual(json.loads(inflated[:-1]),layout())
            self.assertEqual(content.page_count,1)
            self.assertEqual(content.response(gzip.compress(request())),body)
            for invalid in (request(0),request()+bytes(16),qword(0xD5E5F21D,42)*2+bytes(16),
                            gzip.compress(bytes(65537)),b'invalid'):
                with self.assertRaises(ValueError):content.response(invalid)

    def test_installed_thumbnail_paths_and_invalid_image_bindings(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'layout.json'
            for image in ('store/thumbnails/synthetic_top.iff',
                          'shoes/win64/thumbnail/shoe_1234_default.synthetic-guid.iff'):
                value=layout();value['SWAGS'][0][0][0]['logo_guid']=image
                path.write_text(json.dumps(value));NativeStoreLayout(path)
            for image in ('https://example.com/image.iff','store/thumbnails/../secret.iff',
                          'store/thumbnails/sub/file.iff','store/thumbnails/file.png','store/image/../bad'):
                value=layout();value['SWAGS'][0][0][0]['logo_guid']=image
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):NativeStoreLayout(path)

    def test_invalid_layouts_never_served(self):
        values=[{},dict(layout(),version=0),dict(layout(),version=True),dict(layout(),SWAGS=[]),
                dict(layout(),SWAGS=[[]]),dict(layout(),SWAGS=[[[{'title':'bad'}]]])]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'layout.json'
            for value in values:
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):NativeStoreLayout(path)

    def test_http_layout_requires_catalog_and_does_not_mutate_profile(self):
        with self.assertRaises(ValueError):ResearchServer(0,store_layout_path='unused')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);catalog=root/'catalog.json';catalog.write_text(json.dumps([item()]))
            path=root/'layout.json';path.write_text(json.dumps(layout()))
            server=ResearchServer(0,profile_store=root/'profile',store_probe=True,
                                  store_catalog_path=catalog,store_layout_path=path)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                conn.request('POST','/research/store-layout-probe',request())
                response=conn.getresponse();raw=gzip.decompress(response.read());conn.close()
                self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x504521A8)
                self.assertEqual(server.store_layout_responses,1)
                self.assertEqual(server.upload_commits,0)
                self.assertFalse((root/'profile'/'current').exists())
            finally:server.shutdown();server.server_close();thread.join(5)
