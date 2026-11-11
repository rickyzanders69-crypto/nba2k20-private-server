import gzip
import http.client
from pathlib import Path
import struct
import tempfile
import threading
import unittest

from server.mycareer.pricing import attribute_price_response, COMMON, NAME, LEVEL, SAVE_ID
from server.mycareer.registration import LocalCareerRegistration
from server.research_server import ResearchServer
from tests.test_career_registration import request_build, response_id
from tools.scripts.profile_sync_fixture import qword
from tools.scripts.response_fixture import inspect_response_fixture


def price_request(career_id, names=(1, 2), levels=(0, 30)):
    return (b''.join(struct.pack('>IIII', NAME, 0x1423ADD2, name, 0) for name in names)
            + b''.join(qword(LEVEL, level) for level in levels)
            + b''.join(qword(field, career_id if field == SAVE_ID else 0) for field in sorted(COMMON))
            + bytes(16))


class AttributePriceTests(unittest.TestCase):
    def test_switching_registered_careers_uses_selected_build(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder)/'registry.sqlite3'
            first = LocalCareerRegistration(database, 'first-build')
            first_id = response_id(first.register(request_build()))
            second = LocalCareerRegistration(database, 'second-build')
            request = bytearray(request_build())
            for offset in range(0, len(request)-16, 16):
                if struct.unpack_from('>I', request, offset)[0] == NAME:
                    value = struct.unpack_from('>I', request, offset+8)[0]
                    struct.pack_into('>I', request, offset+8, value+100)
            second_id = response_id(second.register(bytes(request)))
            for registry in (first, second):
                self.assertTrue(attribute_price_response(price_request(first_id), registry))
                self.assertTrue(attribute_price_response(price_request(second_id, (101, 102)), registry))
                with self.assertRaises(ValueError):
                    attribute_price_response(price_request(second_id), registry)
                with self.assertRaises(ValueError):
                    attribute_price_response(price_request(0), registry)
            self.assertNotEqual(first.attribute_caps(first_id)[0], first.attribute_caps(second_id)[0])

    def test_cumulative_tables_decode_to_100_vc_for_every_point(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder)/'registry.sqlite3', 'build')
            career_id = response_id(registry.register(request_build()))
            body = attribute_price_response(price_request(career_id), registry)
            report = inspect_response_fixture(body)
            self.assertEqual(report['records'][0]['field_id'], 'e3920695')
            raw = gzip.decompress(body)
            self.assertEqual(struct.unpack_from('>I', raw, 8)[0], 0x504521A8)
            groups = {}
            for offset in range(16, len(raw)-16, 16):
                field = struct.unpack_from('>I', raw, offset)[0]
                groups.setdefault(field, []).append(struct.unpack_from('>Q', raw, offset+8)[0])
            self.assertEqual(groups[LEVEL], [0, 30])
            self.assertEqual(groups[0x3526DBFB], [75, 75])
            for field in (0x3D9CE069, 0xE9FCBD20):
                for start in (0, 75):
                    table = groups[field][start:start+75]
                    self.assertEqual(table[0], 0)
                    self.assertEqual([b-a for a,b in zip(table, table[1:])], [100]*74)
                    # The native cart includes target zero through the selected
                    # delta: zero baseline plus 25 paid points costs 2500 VC.
                    for points in (1, 25, 74):
                        self.assertEqual(table[points], points*100)

    def test_invalid_identity_attributes_levels_and_framing_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder)/'registry.sqlite3', 'build')
            career_id = response_id(registry.register(request_build()))
            invalid = [price_request(0), price_request(career_id+1),
                       price_request(career_id, (999, 2)),
                       price_request(career_id, (1, 1)),
                       price_request(career_id, levels=(0, 76)),
                       price_request(career_id, levels=(0,)),
                       price_request(career_id)[:-1], b'x'*65537]
            for request in invalid:
                with self.subTest(size=len(request)), self.assertRaises(ValueError):
                    attribute_price_response(request, registry)

    def test_opt_in_http_catalog_and_quote_never_change_balance_or_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            server = ResearchServer(0, profile_store=root/'profile', reward_ledger=root/'vc.sqlite3',
                                    vc_probe=True, attribute_prices=True, attribute_purchase_probe=True,
                                    career_registration_db=root/'registry.sqlite3',
                                    career_registration_operation='build', session_update=True)
            career_id = response_id(server.career_registration.register(request_build()))
            before = (root/'registry.sqlite3').read_bytes()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def post(path, body):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    connection.request('POST', path, body)
                    response = connection.getresponse()
                    return response.status, response.getheader('VCFIELDLIST_SIZE'), response.read()
                finally:
                    connection.close()
            try:
                _, _, login = post('/Session/update', b'')
                self.assertIn(b'/research/attribute-prices', gzip.decompress(login))
                self.assertIn(struct.pack('>I', 0x853DA8F7), gzip.decompress(login))
                status, size, body = post('/research/attribute-prices', price_request(career_id))
                self.assertEqual(status, 200)
                self.assertEqual(int(size), len(body))
                self.assertEqual(post('/research/attribute-prices', price_request(999))[0], 400)
                self.assertEqual(server.attribute_quote_rejection, 'unknown quote career')
                self.assertEqual(post('/research/attribute-prices', b'private-invalid-body')[0], 400)
                self.assertNotIn('private', server.attribute_quote_rejection)
                self.assertEqual(post('/research/attribute-prices', price_request(career_id))[0], 200)
                self.assertIsNone(server.attribute_quote_rejection)
                status, _, denied = post('/research/attribute-purchase-probe?private=secret', price_request(career_id))
                self.assertEqual(status, 200)
                self.assertEqual(struct.unpack_from('>I', gzip.decompress(denied), 8)[0], 0x0BADC0DE)
                self.assertEqual(server.attribute_purchase_shape['record_count'], 8)
                self.assertNotIn('secret', str(server.attribute_purchase_shape))
                self.assertTrue(all(set(field)=={'field_id','kind'}
                                    for field in server.attribute_purchase_shape['fields']))
                post('/research/attribute-purchase-probe', b'broken')
                self.assertEqual(server.attribute_purchase_shape, {'parsed': False})
                self.assertEqual(server.reward_ledger.balance('local-research-player'), 0)
                self.assertEqual((root/'registry.sqlite3').read_bytes(), before)
                self.assertEqual(server.profile_counts['/research/attribute-prices'], 2)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)
        with self.assertRaises(ValueError):
            ResearchServer(0, attribute_prices=True)
        with self.assertRaises(ValueError):
            ResearchServer(0, attribute_purchase_probe=True)
