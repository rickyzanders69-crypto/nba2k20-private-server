import struct
import unittest
import binascii

from tools.scripts.profile_bundle import inspect_profile_bundle, prepare_userdata_candidate


def sample():
    data = bytearray(24 + 60 + 8)
    data[:4] = b'BNH"'
    struct.pack_into("<I", data, 4, 76)
    struct.pack_into("<H", data, 20, 1)
    data[24:28] = b"BNDL"
    struct.pack_into("<I", data, 32, 0x01B49992)
    struct.pack_into("<II", data, 24 + 28, 0, 8)
    data[84:] = b"PRIVATE!"
    struct.pack_into("<I", data, 60,
                     binascii.crc32(b"PRIVATE!$!/UiZ133tHax0r@SRSLY!"))
    return data


class ProfileBundleTests(unittest.TestCase):
    def test_candidate_changes_only_registration_and_preserves_source(self):
        source = sample()
        struct.pack_into("<I", source, 32, 0x1FFD2365)
        original = bytes(source)
        candidate = prepare_userdata_candidate(original)
        expected = bytearray(original)
        struct.pack_into("<I", expected, 32, 0x01B49992)
        self.assertEqual(candidate, bytes(expected))
        self.assertEqual(bytes(source), original)
        self.assertEqual(inspect_profile_bundle(candidate, verify_checksums=True)
                         ["sections"][0]["section_id"], "01b49992")

    def test_candidate_rejects_unknown_section_and_corruption(self):
        with self.assertRaises(ValueError):
            prepare_userdata_candidate(bytes(sample()))
        data = sample()
        struct.pack_into("<I", data, 32, 0x1FFD2365)
        data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            prepare_userdata_candidate(bytes(data))

    def test_checksum_and_corruption(self):
        data = sample()
        report = inspect_profile_bundle(bytes(data), verify_checksums=True)
        self.assertEqual(report["sections"][0]["checksums"], {"primary": True})
        data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            inspect_profile_bundle(bytes(data), verify_checksums=True)

    def test_section_signature_and_auxiliary_span_bounds(self):
        data = sample()
        data[24] ^= 1
        with self.assertRaisesRegex(ValueError, "section signature"):
            inspect_profile_bundle(bytes(data))
        data = sample()
        struct.pack_into("<II", data, 24 + 0x0C, 9999, 1)
        with self.assertRaisesRegex(ValueError, "checksum span"):
            inspect_profile_bundle(bytes(data), verify_checksums=True)

    def test_nonempty_auxiliary_checksums_are_required(self):
        data = sample()
        for span, crc in ((0x0C, 0x18), (0x28, 0x30)):
            struct.pack_into("<II", data, 24 + span, 0, 3)
            struct.pack_into("<I", data, 24 + crc,
                             binascii.crc32(b"PRI$!/UiZ133tHax0r@SRSLY!"))
        report = inspect_profile_bundle(bytes(data), verify_checksums=True)
        self.assertEqual(len(report["sections"][0]["checksums"]), 3)
        data[24 + 0x30] ^= 1
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            inspect_profile_bundle(bytes(data), verify_checksums=True)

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
