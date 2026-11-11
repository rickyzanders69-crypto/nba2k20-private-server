from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import gzip
import http.client
from pathlib import Path
import sqlite3
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from server.mycareer.registration import LocalCareerRegistration, SCHEMA, QWORD, SAVE_ID, validated_build
from server.research_server import ResearchServer


def request_build(change=0):
    records = []
    for field, (marker, count) in sorted(SCHEMA.items()):
        for index in range(count):
            value = 0 if field == SAVE_ID else (index+1 if count == 24 else 10)
            if field == 0x87258423:
                value += change
            records.append(struct.pack('>IIQ', field, marker, value) if marker == QWORD else
                           struct.pack('>IIII', field, marker, value, 0))
    return b''.join(records) + bytes(16)


def response_id(body):
    raw = gzip.decompress(body)
    return next(struct.unpack_from('>Q', raw, i+8)[0]
                for i in range(0, len(raw)-16, 16) if struct.unpack_from('>I', raw, i)[0] == SAVE_ID)


class RegistrationTests(unittest.TestCase):
    def test_retry_restart_and_two_identical_builds(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / 'career.sqlite3'
            first = LocalCareerRegistration(database, 'test-slot-1')
            body = first.register(request_build())
            self.assertEqual(response_id(body), 2)
            self.assertEqual(gzip.decompress(body)[16:-32], validated_build(request_build()))
            self.assertEqual(body, first.register(gzip.compress(request_build())))
            self.assertEqual(body, LocalCareerRegistration(database, 'test-slot-1').register(request_build()))
            self.assertEqual(response_id(LocalCareerRegistration(database, 'test-slot-2').register(request_build())), 3)
            with self.assertRaises(ValueError):
                first.register(request_build(1))
            self.assertEqual(body, first.register(request_build()))

    def test_concurrent_retries_allocate_once(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder) / 'career.sqlite3', 'one-operation')
            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(lambda _: response_id(registry.register(request_build())), range(16)))
            self.assertEqual(results, [2]*16)

    def test_unused_identifier_word_does_not_change_build_or_retry(self):
        original = request_build()
        native = bytearray(original)
        for offset in range(0, len(native)-16, 16):
            if struct.unpack_from('>I', native, offset+4)[0] == 0x1423ADD2:
                native[offset+12:offset+16] = bytes.fromhex('89abcdef')
        self.assertEqual(validated_build(original), validated_build(bytes(native)))
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder)/'career.sqlite3', 'test')
            self.assertEqual(registry.register(original), registry.register(bytes(native)))

    def test_reserved_new_save_placeholder_one_reuses_registration(self):
        original = request_build()
        pending = original.replace(struct.pack('>IIQ', SAVE_ID, QWORD, 0),
                                   struct.pack('>IIQ', SAVE_ID, QWORD, 1))
        self.assertEqual(validated_build(original), validated_build(pending))
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder)/'career.sqlite3', 'test')
            self.assertEqual(registry.register(original), registry.register(pending))

    def test_followup_with_assigned_id_is_idempotent_but_foreign_id_rejected(self):
        original = request_build()
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder)/'career.sqlite3'
            registry = LocalCareerRegistration(database, 'test')
            response = registry.register(original)
            assigned = response_id(response)
            def claimed(value):
                return original.replace(struct.pack('>IIQ', SAVE_ID, QWORD, 0),
                                        struct.pack('>IIQ', SAVE_ID, QWORD, value))
            self.assertEqual(response, registry.register(claimed(assigned)))
            self.assertEqual(response, LocalCareerRegistration(database, 'test').register(claimed(assigned)))
            with self.assertRaises(ValueError):
                registry.register(claimed(assigned+1))
            with self.assertRaises(ValueError):
                LocalCareerRegistration(database, 'other').register(claimed(assigned))

    def test_varied_build_fields_preserved_without_build_name_whitelist(self):
        # Synthetic variants exercise data preservation, not native legality of
        # any particular combination or full in-game coverage.
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder)/'career.sqlite3'
            ids = set()
            for variant in range(45):
                body = bytearray(request_build())
                for offset in range(0, len(body)-16, 16):
                    field, marker = struct.unpack_from('>II', body, offset)
                    if field in (0x801F78B9, 0xA517A20C, 0xB043A83D, 0x92F5E6FC):
                        struct.pack_into('>I', body, offset+8, 100+variant)
                    elif field not in (SAVE_ID, 0x68B693B2) and marker == QWORD:
                        struct.pack_into('>Q', body, offset+8, 50+variant)
                body = bytes(body)
                response = LocalCareerRegistration(database, f'variant-{variant}').register(body)
                self.assertEqual(gzip.decompress(response)[16:-32], validated_build(body))
                ids.add(response_id(response))
            self.assertEqual(len(ids), 45)

    def test_reject_malformed_and_existing_id(self):
        for body in (b'broken', request_build()+b'trailer', b'x'*65537, request_build()[:-16]):
            with self.assertRaises(ValueError):
                validated_build(body)
        body = request_build().replace(struct.pack('>IIQ', SAVE_ID, QWORD, 0),
                                       struct.pack('>IIQ', SAVE_ID, QWORD, 2))
        with self.assertRaises(ValueError):
            validated_build(body)

    def test_storage_failure_never_returns_success(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = LocalCareerRegistration(Path(folder) / 'career.sqlite3', 'test')
            with patch.object(registry, '_connect', side_effect=sqlite3.OperationalError('failure')):
                with self.assertRaises(sqlite3.Error):
                    registry.register(request_build())

    def test_corrupt_record_and_duplicate_attribute_rejected(self):
        body = request_build().replace(struct.pack('>IIII', 0x68B693B2, 0x1423ADD2, 2, 0),
                                       struct.pack('>IIII', 0x68B693B2, 0x1423ADD2, 1, 0))
        with self.assertRaises(ValueError):
            validated_build(body)
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / 'career.sqlite3'
            registry = LocalCareerRegistration(database, 'test')
            registry.register(request_build())
            with closing(sqlite3.connect(database)) as connection:
                connection.execute("UPDATE registrations SET build=?", (b'corrupt',))
                connection.commit()
            with self.assertRaises(ValueError):
                registry.register(request_build())

    def test_http_committed_response_and_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            server = ResearchServer(0, profile_store=root/'profile',
                career_registration_db=root/'career.sqlite3', career_registration_operation='test')
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def post(body, headers=None):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    connection.request('POST', '/research/career-register', body, headers or {})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()
            try:
                status, body = post(request_build())
                self.assertEqual(status, 200)
                self.assertEqual(response_id(body), 2)
                self.assertEqual(post(request_build()), (status, body))
                self.assertEqual(post(request_build(1))[0], 400)
                self.assertEqual(server.registration_attempts, 3)
                self.assertEqual(server.registration_rejection, 'operation already belongs to another build')
                # Reject the advertised size before sending an oversized body.
                self.assertEqual(post(b'', {'Content-Length': '65537'})[0], 413)
                with patch.object(server.career_registration, '_connect', side_effect=sqlite3.OperationalError('failure')):
                    self.assertEqual(post(request_build())[0], 503)
                _, login = server.profile_fixture.response('/Session/login', server.server_port)
                self.assertIn(b'/research/career-register', gzip.decompress(login))
                with self.assertRaises(ValueError):
                    server.profile_fixture.response('/research/career-register', server.server_port)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_explicit_operation_and_exclusive_mode(self):
        for kwargs in ({'career_registration_db': 'unused'},
                       {'career_registration_operation': 'unused'},
                       {'career_registration_db': 'unused', 'career_registration_operation': 'test'}):
            with self.assertRaises(ValueError):
                ResearchServer(0, **kwargs)


class AutomaticRegistrationTests(unittest.TestCase):
    def test_automatic_builds_retry_restart_ownership_and_identical_new_creation(self):
        from server.mycareer.registration import AutomaticCareerRegistration
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/'registry.sqlite3'
            registry=AutomaticCareerRegistration(db,'player-one')
            first=registry.register(request_build())
            second=registry.register(request_build(1))
            self.assertNotEqual(response_id(first),response_id(second))
            reopened=AutomaticCareerRegistration(db,'player-one')
            self.assertEqual(first,reopened.register(request_build()))
            assigned=request_build().replace(struct.pack('>IIQ',SAVE_ID,QWORD,0),struct.pack('>IIQ',SAVE_ID,QWORD,response_id(first)))
            self.assertEqual(first,reopened.register(assigned))
            foreign=AutomaticCareerRegistration(db,'player-two')
            with self.assertRaises(ValueError):foreign.register(assigned)
            with self.assertRaises(ValueError):foreign.attribute_caps(response_id(first))
            other=foreign.register(request_build())
            self.assertNotEqual(response_id(first),response_id(other))
            reopened.complete_creation(response_id(first))
            third=reopened.register(request_build())
            self.assertNotEqual(response_id(first),response_id(third))
            self.assertEqual(first,reopened.register(assigned))

    def test_concurrent_initial_retries_have_one_identity(self):
        from server.mycareer.registration import AutomaticCareerRegistration
        with tempfile.TemporaryDirectory() as folder:
            registry=AutomaticCareerRegistration(Path(folder)/'registry.sqlite3','player')
            with ThreadPoolExecutor(max_workers=8) as pool:
                ids=list(pool.map(lambda _:response_id(registry.register(request_build())),range(16)))
            self.assertEqual(len(set(ids)),1)
