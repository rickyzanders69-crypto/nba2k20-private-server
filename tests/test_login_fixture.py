import gzip
import struct
import unittest

from tools.scripts.login_fixture import inspect_login_subset_fixture
from tools.scripts.service_fixture import build_demo_fixture


def envelope(services, result=0x504521A8, session=1):
    # Independently arranged outer table and explicit payload reference.
    return (struct.pack(">IIii", 0xB5017D25, 0x36182E83, 0, len(services))
            + struct.pack(">IIQ", 0xDA780E45, 0x3D9E5089, session)
            + struct.pack(">IIII", 0xE3920695, 0x1423ADD2, result, 0)
            + bytes(16) + services)


class LoginSubsetFixtureTests(unittest.TestCase):
    def test_independent_outer_table_and_raw_gzip_nested_services(self):
        services = build_demo_fixture()
        for nested in (services, gzip.compress(services, mtime=0)):
            data = envelope(nested)
            report = inspect_login_subset_fixture(data)
            self.assertEqual(report["services"]["service_count"], 2)
            self.assertFalse(report["game_compatible"])
            self.assertEqual(inspect_login_subset_fixture(gzip.compress(data, mtime=0)),
                             {**report, "wrapper": "gzip"})

    def test_session_values_are_never_returned(self):
        services = build_demo_fixture()
        expected = inspect_login_subset_fixture(envelope(services, session=1))
        self.assertEqual(inspect_login_subset_fixture(
            envelope(services, session=0x123456789ABCDEF0)), expected)

    def test_zero_session_wrong_result_types_duplicates_and_missing_fields(self):
        services = build_demo_fixture()
        data = envelope(services)
        wrong_type = bytearray(data)
        struct.pack_into(">I", wrong_type, 20, 0x39132C3B)
        duplicate = data[:16] + data
        for invalid in (envelope(services, session=0), envelope(services, result=99),
                        bytes(wrong_type), duplicate, data[16:]):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                inspect_login_subset_fixture(invalid)

    def test_nested_corruption_and_outer_reference_bounds(self):
        services = build_demo_fixture()
        malformed = bytearray(services)
        struct.pack_into(">i", malformed, 24, 0x7FFFFFFF)
        invalid_outer = bytearray(envelope(services))
        struct.pack_into(">i", invalid_outer, 12, 0x7FFFFFFF)
        for invalid in (envelope(bytes(malformed)), envelope(b"truncated"),
                        envelope(gzip.compress(services, mtime=0)[:-1]), bytes(invalid_outer)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                inspect_login_subset_fixture(invalid)
