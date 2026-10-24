import gzip
import http.client
import struct
import tempfile
import threading
import unittest

from server.name_validation import name_validation_response
from server.research_server import ResearchServer
from tools.scripts.response_fixture import inspect_response_fixture


def request_for(*names):
    records = b''
    payload = b''
    for name in names:
        value = name + b'\0'
        records += struct.pack('>IIii', 0x6E46752F, 0x6E46752F, len(payload), len(value))
        payload += value
    return records + bytes(16) + payload


class NameValidationTests(unittest.TestCase):
    def test_http_validation_and_malformed_input(self):
        with tempfile.TemporaryDirectory() as folder:
            server = ResearchServer(0, profile_store=folder, name_validation=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for payload, expected in ((request_for(b'Alex', b'Alex'), 200), (b'broken', 400)):
                    connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        connection.request('POST', '/research/name-validation', body=payload)
                        response = connection.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, expected)
                        if expected == 200:
                            self.assertEqual(int(response.getheader('VCFIELDLIST_SIZE')), len(body))
                            self.assertEqual(len(inspect_response_fixture(body)['records']), 3)
                    finally:
                        connection.close()
                self.assertEqual(server.profile_counts['/research/name-validation'], 1)
                self.assertIsNone(server.profile_store.read())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_two_names_produce_two_boolean_results(self):
        raw = gzip.decompress(name_validation_response(request_for(b'Alex', b"O'Neal")))
        report = inspect_response_fixture(raw)
        self.assertEqual([r['kind'] for r in report['records']],
                         ['identifier-dword', 'boolean-dword', 'boolean-dword'])
        self.assertEqual(struct.unpack_from('>I', raw, 24)[0], 1)
        self.assertEqual(struct.unpack_from('>I', raw, 40)[0], 1)
        self.assertNotIn(b'Alex', raw)

    def test_bad_syntax_is_rejected_in_boolean(self):
        for value in (b'', b'123', b'Alex<>', b'A' * 21, b'   '):
            raw = gzip.decompress(name_validation_response(request_for(value)))
            self.assertEqual(struct.unpack_from('>I', raw, 24)[0], 0)

    def test_malformed_requests_fail_closed(self):
        for raw in (bytes(16), request_for(b'A', b'B', b'C'), b'x' * 4097, b'broken'):
            with self.assertRaises(ValueError):
                name_validation_response(raw)

    def test_service_is_explicitly_opt_in(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, name_validation=True)
        with tempfile.TemporaryDirectory() as folder:
            with ResearchServer(0, profile_store=folder) as server:
                self.assertNotIn('/research/name-validation', server.profile_fixture.routes)
            with ResearchServer(0, profile_store=folder, name_validation=True) as server:
                fixture = server.profile_fixture
                self.assertIn('/research/name-validation', fixture.routes)
                _, body = fixture.response('/Session/login', server.server_port)
                self.assertIn(struct.pack('>I', 0x0635C793), gzip.decompress(body))
