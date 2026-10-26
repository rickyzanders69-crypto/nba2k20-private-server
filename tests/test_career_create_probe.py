import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest

from server.research_server import ResearchServer


class CareerCreateProbeTests(unittest.TestCase):
    def test_opt_in_negative_registration_has_no_id_or_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            server = ResearchServer(0, profile_store=root / 'profile',
                                    session_update=True, career_create_probe=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def request(method, path, body=None, headers=None):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    connection.request(method, path, body=body, headers=headers or {})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()

            try:
                for path in ('/Session/login', '/Session/update'):
                    status, body = request('POST', path, b'')
                    self.assertEqual(status, 200)
                    self.assertIn(struct.pack('>I', 0xEF890E83), gzip.decompress(body))
                before = sorted(p.relative_to(root) for p in root.rglob('*') if p.is_file())
                payload = struct.pack('>IIQ', 0x87258423, 0x3D9E5089, 123456789) + bytes(16)
                for _ in range(2):
                    status, body = request('POST', '/research/career-create-probe?secret=private', payload)
                    self.assertEqual(status, 200)
                    # Exactly one negative RESULT record: no career ID or success.
                    self.assertEqual(gzip.decompress(body),
                        struct.pack('>IIII', 0xE3920695, 0x1423ADD2, 0x0BADC0DE, 0) + bytes(16))
                _, body = request('GET', '/health')
                report = json.loads(body)
                self.assertEqual(report['last_career_create_shape'], {
                    'parsed': True, 'fields': [{'field_id': '87258423', 'kind': 'unsigned-qword'}],
                    'record_count': 1})
                self.assertNotIn(b'123456789', body)
                self.assertNotIn(b'private', body)
                # Reject from the advertised length, without an unread payload
                # causing Windows to reset the socket before the 413 is read.
                status, _ = request('POST', '/research/career-create-probe', b'', {'Content-Length':'65537'})
                self.assertEqual(status, 413)
                request('POST', '/research/career-create-probe', b'broken')
                self.assertEqual(server.career_create_shape, {'parsed': False})
                after = sorted(p.relative_to(root) for p in root.rglob('*') if p.is_file())
                self.assertEqual(before, after)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_disabled_by_default_and_requires_storage(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, career_create_probe=True)
        with tempfile.TemporaryDirectory() as folder:
            with ResearchServer(0, profile_store=Path(folder)) as server:
                self.assertNotIn('/research/career-create-probe', server.profile_fixture.routes)
                _, body = server.profile_fixture.response('/Session/login', server.server_port)
                self.assertNotIn(struct.pack('>I', 0xEF890E83), gzip.decompress(body))
