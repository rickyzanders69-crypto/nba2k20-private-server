import binascii
import gzip
import http.client
import struct
import threading
import unittest

from server.research_server import ResearchServer
from tools.scripts.profile_sync_fixture import ProfileSyncFixture


def synthetic_bundle():
    data = bytearray(92)
    data[:4] = b'BNH"'
    struct.pack_into('<I', data, 4, 76)
    struct.pack_into('<H', data, 20, 1)
    data[24:28] = b'BNDL'
    struct.pack_into('<I', data, 32, 0x01B49992)
    struct.pack_into('<II', data, 52, 0, 8)
    data[84:] = b'TESTONLY'
    struct.pack_into('<I', data, 60, binascii.crc32(b'TESTONLY$!/UiZ133tHax0r@SRSLY!'))
    return bytes(data)


class ProfileSyncServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = synthetic_bundle()
        cls.server = ResearchServer(0, profile_bundle=cls.bundle)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(5)

    def post(self, path, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            connection.request('POST', path, body=b'PRIVATE-CREDENTIAL', headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_download_preserves_payload_and_announces_native_length(self):
        status, headers, body = self.post('/research/userdata-download?private=query')
        self.assertEqual(status, 200)
        boundary = int(headers['VCFIELDLIST_SIZE'])
        self.assertEqual(len(body), int(headers['Content-Length']))
        self.assertEqual(body[boundary:], self.bundle)
        metadata = gzip.decompress(body[:boundary])
        self.assertEqual(struct.unpack_from('>IIQ', metadata, 16),
                         (0x53D25BE9, 0x3D9E5089, len(self.bundle)))
        self.assertNotIn('Content-Encoding', headers)
        self.assertNotIn(b'PRIVATE-CREDENTIAL', body)

    def test_login_catalog_uses_actual_listener_port(self):
        status, headers, body = self.post('/Session/login')
        self.assertEqual(status, 200)
        self.assertEqual(len(body), int(headers['VCFIELDLIST_SIZE']))
        raw = gzip.decompress(body)
        self.assertEqual(struct.unpack_from('>IIQ', raw, 16), (0xDA780E45, 0x3D9E5089, 1))
        self.assertIn(f'http://127.0.0.1:{self.server.server_port}/research/account-data'.encode(), raw)
        self.assertNotIn(b'PRIVATE-CREDENTIAL', raw)

    def test_enumeration_matches_download_length(self):
        status, _, body = self.post('/research/userdata-enumerate')
        self.assertEqual(status, 200)
        self.assertEqual(struct.unpack_from('>IIQ', gzip.decompress(body), 32),
                         (0x38144069, 0x3D9E5089, len(self.bundle)))

    def test_account_has_verified_result_framing(self):
        for path in ('/research/account-data',):
            status, headers, body = self.post(path)
            self.assertEqual(status, 200)
            self.assertEqual(struct.unpack_from('>I', gzip.decompress(body), 8)[0], 0x504521A8)
            self.assertEqual(len(body), int(headers['VCFIELDLIST_SIZE']))

    def test_unsupported_upload_is_not_faked(self):
        self.assertEqual(self.post('/research/userdata-upload')[0], 501)
        self.assertEqual(self.post('/Session/update')[0], 501)

    def test_profile_mode_rejects_transfer_encoding(self):
        self.assertEqual(self.post('/Session/login', {'Transfer-Encoding': 'chunked'})[0], 400)

    def test_validation_and_mode_exclusion(self):
        bad = bytearray(self.bundle); bad[-1] ^= 1
        with self.assertRaises(ValueError): ProfileSyncFixture(bad)
        with self.assertRaises(ValueError): ResearchServer(0, minimal_account_data=True, profile_bundle=self.bundle)
        wrong = bytearray(self.bundle); struct.pack_into('<I', wrong, 32, 1)
        with self.assertRaises(ValueError): ProfileSyncFixture(wrong)

    def test_health_exposes_counts_without_profile_or_query_data(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            connection.request('GET', '/health')
            response = connection.getresponse()
            import json
            report = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(report['mode'], 'local-profile-probe')
            self.assertFalse(report['complete_online_support'])
            self.assertFalse(report['game_compatible'])
            self.assertNotIn('/Session/update', report['responses'])
            self.assertTrue(all(isinstance(count,int) and count>=0 for count in report['responses'].values()))
            self.assertNotIn('bundle', report)
        finally:
            connection.close()


class SessionUpdateTests(unittest.TestCase):
    def test_opt_in_renewal_preserves_key_and_omits_catalog(self):
        fixture = ProfileSyncFixture(synthetic_bundle(), session_update=True)
        boundary, body = fixture.response('/Session/update', 20218)
        self.assertEqual(boundary, len(body))
        self.assertEqual(gzip.decompress(body), struct.pack(
            '>IIIIIIQ', 0xE3920695, 0x1423ADD2, 0x504521A8, 0,
            0xDA780E45, 0x3D9E5089, 1) + bytes(16))
        _, login = fixture.response('/Session/login', 20218)
        self.assertIn(struct.pack('>I', 0xB5017D25), gzip.decompress(login))

    def test_update_requires_explicit_profile_probe(self):
        with self.assertRaises(ValueError): ResearchServer(0, session_update=True)
        with self.assertRaises(ValueError):
            ProfileSyncFixture(synthetic_bundle()).response('/Session/update', 20218)

    def test_update_transport_and_counter(self):
        server = ResearchServer(0, profile_bundle=synthetic_bundle(), session_update=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            connection.request('POST', '/Session/update?secret=discarded', body=b'secret')
            response = connection.getresponse()
            body = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(int(response.getheader('VCFIELDLIST_SIZE')), len(body))
            self.assertIsNone(response.getheader('Content-Encoding'))
            self.assertNotIn(b'secret', gzip.decompress(body))
            self.assertEqual(server.profile_counts['/Session/update'], 1)
        finally:
            connection.close()
            server.shutdown(); server.server_close(); thread.join(5)


class NegativeUploadProbeTests(unittest.TestCase):
    def test_empty_enumeration_and_confirmed_upload_catalog(self):
        fixture = ProfileSyncFixture(synthetic_bundle(), upload_probe=True)
        _, body = fixture.response('/research/userdata-enumerate', 20218)
        self.assertEqual(gzip.decompress(body), struct.pack(
            '>IIIIIIQ', 0xE3920695, 0x1423ADD2, 0x504521A8, 0,
            0xBCA73CB1, 0x3D9E5089, 0) + bytes(16))
        _, body = fixture.response('/Session/login', 20218)
        raw = gzip.decompress(body)
        self.assertIn(struct.pack('>I', 0x8290B650), raw)
        self.assertIn(b'/research/userdata-upload', raw)
        self.assertNotIn(b'/research/userdata-download', raw)
        with self.assertRaises(ValueError): fixture.response('/research/userdata-download', 20218)

    def test_probe_requires_explicit_profile_mode(self):
        with self.assertRaises(ValueError): ResearchServer(0, upload_probe=True)
        fixture = ProfileSyncFixture(synthetic_bundle())
        with self.assertRaises(ValueError): fixture.response('/research/userdata-upload', 20218)

    def test_upload_is_discarded_and_never_acknowledged_as_success(self):
        server = ResearchServer(0, profile_bundle=synthetic_bundle(), upload_probe=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            secret = b'PRIVATE-UNSTORED-PROFILE'
            connection.request('POST', '/research/userdata-upload?private=query', body=secret)
            response = connection.getresponse(); body = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(int(response.getheader('VCFIELDLIST_SIZE')), len(body))
            self.assertIsNone(response.getheader('Content-Encoding'))
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(body),8)[0], 0x0BADC0DE)
            self.assertNotIn(secret, gzip.decompress(body))
            self.assertEqual(server.upload_attempts,1)
            self.assertEqual(server.upload_body_bytes,len(secret))
            self.assertEqual(server.upload_format_hint,"unknown")
            self.assertIsNone(server.upload_fieldlist_size)
            self.assertEqual(server.profile_counts['/research/userdata-upload'],1)
        finally:
            connection.close(); server.shutdown(); server.server_close(); thread.join(5)

    def test_upload_invalid_framing_is_not_consumed_or_successful(self):
        server = ResearchServer(0, profile_bundle=synthetic_bundle(), upload_probe=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            connection.request('POST','/research/userdata-upload',body=b'x',headers={'Transfer-Encoding':'chunked'})
            response=connection.getresponse(); response.read()
            self.assertEqual(response.status,400)
            self.assertEqual(server.upload_attempts,1)
            self.assertEqual(server.upload_body_bytes,0)
            self.assertEqual(server.profile_counts['/research/userdata-upload'],0)
        finally:
            connection.close(); server.shutdown(); server.server_close(); thread.join(5)


    def test_format_hints_and_health_never_include_payload_or_query(self):
        import json
        server = ResearchServer(0, profile_bundle=synthetic_bundle(), upload_probe=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            total=0
            for body,hint,boundary,expected in (
                (b'BNH"TEST','decoded-bundle','2',2),
                (b'EBNHTEST','encrypted-bundle','999',None),
                (b'\x1f\x8bPRIVATE','gzip-prefix','private',None)):
                connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                try:
                    connection.request('POST','/research/userdata-upload?secret-query',body=body,
                                       headers={'VCFIELDLIST_SIZE':boundary})
                    response=connection.getresponse();response.read()
                    self.assertEqual(response.status,200)
                    self.assertEqual(server.upload_format_hint,hint)
                    self.assertEqual(server.upload_fieldlist_size,expected)
                    total+=len(body)
                finally:connection.close()
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                connection.request('GET','/health');response=connection.getresponse();raw=response.read()
                report=json.loads(raw)
                self.assertEqual(report['negative_upload_probe']['discarded_body_bytes'],total)
                self.assertEqual(report['negative_upload_probe']['attempts'],3)
                self.assertFalse(report['game_compatible'])
                self.assertNotIn(b'PRIVATE',raw);self.assertNotIn(b'secret-query',raw)
            finally:connection.close()
        finally:
            server.shutdown();server.server_close();thread.join(5)
