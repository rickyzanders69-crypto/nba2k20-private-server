import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest

from server.profile_store import LocalProfileStore
from server.research_server import ResearchServer
from tools.scripts.profile_sync_fixture import ProfileSyncFixture, STORE_PROBE_SERVICES, qword


class StoreProbeTests(unittest.TestCase):
    def test_routes_opt_in_on_login_and_renewal_and_negative_only(self):
        with tempfile.TemporaryDirectory() as folder:
            store = LocalProfileStore(Path(folder))
            normal = ProfileSyncFixture(store=store, session_update=True)
            probe = ProfileSyncFixture(store=store, session_update=True, store_probe=True)
            for service, route in STORE_PROBE_SERVICES:
                self.assertNotIn(route, normal.routes)
                for login in ('/Session/login', '/Session/update'):
                    _, body = probe.response(login, 20218)
                    raw = gzip.decompress(body)
                    self.assertIn(struct.pack('>I', service), raw)
                    self.assertIn(('http://127.0.0.1:20218' + route).encode() + b'\0', raw)
                _, body = probe.response(route, 20218)
                self.assertEqual(struct.unpack_from('>I', gzip.decompress(body), 8)[0], 0x0BADC0DE)

    def test_http_metadata_only_limits_and_no_save_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            server = ResearchServer(0, profile_store=Path(folder), store_probe=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def post(route, body):
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    conn.request('POST', route + '?private_query=never_retain', body)
                    response = conn.getresponse()
                    return response.status, response.read()
                finally:
                    conn.close()
            try:
                request = qword(0xD5E5F21D, 987654321) + bytes(16)
                for _, route in STORE_PROBE_SERVICES:
                    for body in (request, gzip.compress(request)):
                        status, response = post(route, body)
                        self.assertEqual(status, 200)
                        self.assertEqual(struct.unpack_from('>I', gzip.decompress(response), 8)[0], 0x0BADC0DE)
                        self.assertEqual(server.store_shapes[route]['fields'],
                                         [{'field_id': 'd5e5f21d', 'kind': 'unsigned-qword'}])
                    query = 'PAGE:TKWORLD_PARK_CLOTHING_STORE'.encode('utf-16be') + b'\xa5\xa5'
                    wide = struct.pack('>IIII', 0x952EF509, 0x7A4D534C, 0, len(query)) + bytes(16) + query
                    self.assertEqual(post(route, wide)[0], 200)
                    self.assertTrue(server.store_shapes[route]['parsed'])
                    self.assertEqual(post(route, b'x' * 65537)[0], 413)
                    self.assertEqual(post(route, b'invalid')[0], 200)
                    self.assertEqual(server.store_shapes[route],
                                     {'parsed': False, 'failure_reason': 'table-terminator'})
                    unknown = struct.pack('>IIII', 0x952EF509, 0xDEADBEEF, 0, 0) + bytes(16)
                    self.assertEqual(post(route, unknown)[0], 200)
                    self.assertEqual(server.store_shapes[route],
                                     {'parsed': False, 'failure_reason': 'field-type'})
                self.assertNotIn('987654321', json.dumps(server.store_shapes))
                self.assertNotIn('never_retain', json.dumps(server.store_shapes))
                self.assertEqual(server.upload_commits, 0)
                self.assertFalse((Path(folder) / 'current').exists())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_requires_private_profile_storage(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, store_probe=True)
        with self.assertRaises(ValueError):
            ProfileSyncFixture(store_probe=True)
