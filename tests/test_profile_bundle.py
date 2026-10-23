import struct
import unittest

from tools.scripts.profile_bundle import inspect_profile_bundle


def sample():
    data = bytearray(24 + 60 + 8)
    data[:4] = b'BNH"'
    struct.pack_into("<I", data, 4, 76)
    struct.pack_into("<H", data, 20, 1)
    struct.pack_into("<I", data, 32, 0x01B49992)
    struct.pack_into("<II", data, 24 + 28, 0, 8)
    data[84:] = b"PRIVATE!"
    return data


class ProfileBundleTests(unittest.TestCase):
    def test_reports_offsets_without_exposing_payload(self):
        report = inspect_profile_bundle(bytes(sample()))
        self.assertEqual(report["section_count"], 1)
        self.assertEqual(report["sections"][0]["section_id"], "01b49992")
        self.assertEqual(report["sections"][0]["payload_offset"], 84)
        self.assertEqual(report["sections"][0]["payload_bytes"], 8)
        self.assertNotIn("PRIVATE", str(report))

    def test_malformed_bounds_and_signature(self):
        for offset, value in ((4, 1000), (28, 1000), (52, 1000), (56, 1000)):
            data = sample()
            struct.pack_into("<I", data, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                inspect_profile_bundle(bytes(data))
        for data in (b"", bytes(24), bytes(sample()[:40])):
            with self.assertRaises(ValueError):
                inspect_profile_bundle(data)

    def test_empty_structure_is_not_claimed_as_a_valid_profile(self):
        data = bytearray(24)
        data[:4] = b'BNH"'
        struct.pack_into("<I", data, 4, 16)
        report = inspect_profile_bundle(bytes(data))
        self.assertEqual(report["section_count"], 0)
        self.assertIn("unverified", report["validation"])
