import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
import zlib

from server.profile_store import LocalProfileStore
from server.research_server import ResearchServer
from tools.scripts.profile_sync_fixture import ProfileSyncFixture, qword


class NeighborhoodProbeTests(unittest.TestCase):
    def test_opt_in_catalog_on_login_and_renewal_and_never_world_success(self):
        with tempfile.TemporaryDirectory() as folder:
            store=LocalProfileStore(Path(folder))
            normal=ProfileSyncFixture(store=store,session_update=True)
            probe=ProfileSyncFixture(store=store,session_update=True,neighborhood_probe=True)
            self.assertNotIn('/research/world-search-probe',normal.routes)
            self.assertEqual(zlib.crc32(b'WORLD:SEARCH'),0xA7CFB52A)
            for route in ('/Session/login','/Session/update'):
                _,body=probe.response(route,20218)
                raw=gzip.decompress(body)
                self.assertIn(b'/research/world-search-probe\0',raw)
                self.assertIn(struct.pack('>I',0xA7CFB52A),raw)
            _,body=probe.response('/research/world-search-probe',20218)
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(body),8)[0],0x0BADC0DE)

    def test_http_shape_only_bounded_and_no_profile_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            server=ResearchServer(0,profile_store=Path(folder),session_update=True,neighborhood_probe=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def post(body):
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                try:
                    conn.request('POST','/research/world-search-probe?private_query=do_not_retain',body)
                    response=conn.getresponse();return response.status,response.read()
                finally:conn.close()
            try:
                request=qword(0x12345678,987654321)+bytes(16)
                for body in (request,gzip.compress(request)):
                    status,response=post(body)
                    self.assertEqual(status,200)
                    self.assertEqual(struct.unpack_from('>I',gzip.decompress(response),8)[0],0x0BADC0DE)
                    self.assertEqual(server.neighborhood_shape,{'parsed':True,'fields':[{'field_id':'12345678','kind':'unsigned-qword'}],'record_count':1})
                    self.assertNotIn('987654321',json.dumps(server.neighborhood_shape))
                retained_shape=server.neighborhood_shape
                for size in (65537, 65537, 131072, 1024 * 1024):
                    status,_=post(b'x'*size);self.assertEqual(status,413)
                    self.assertEqual(server.neighborhood_shape,retained_shape)
                status,_=post(b'invalid');self.assertEqual(status,200)
                self.assertEqual(server.neighborhood_shape,{'parsed':False})
                self.assertEqual(server.upload_commits,0)
                self.assertFalse((Path(folder)/'current').exists())
            finally:server.shutdown();server.server_close();thread.join(5)

    def test_server_probe_requires_profile_store(self):
        with self.assertRaises(ValueError):ResearchServer(0,neighborhood_probe=True)

