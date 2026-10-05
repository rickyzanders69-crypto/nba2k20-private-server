import gzip
import struct
import unittest

from tools.scripts.response_fixture import MAX_BYTES, inspect_response_fixture


def inline(field_id=1):
    return struct.pack(">IIQ", field_id, 0x3D9E5089, 99)


def reference(marker, offset, count):
    return struct.pack(">IIii", 2, marker, offset, count)


class ResponseFixtureTests(unittest.TestCase):
    def test_raw_and_gzip_metadata_excludes_values(self):
        data = inline() + bytes(16)
        raw = inspect_response_fixture(data)
        zipped = inspect_response_fixture(gzip.compress(data, mtime=0))
        self.assertEqual(zipped, {**raw, "wrapper": "gzip"})
        self.assertEqual(raw["records"], [{"offset": 0, "field_id": "00000001",
                         "marker": "3d9e5089", "kind": "unsigned-qword"}])

    def test_payload_base_after_whole_table_and_width(self):
        data = inline() + reference(0x6E46752F, 0, 4)
        data += reference(0x7A4D534C, 4, 2) + bytes(16) + b"abc\0\0Z\0\0"
        result = inspect_response_fixture(data)
        self.assertEqual(result["payload_base"], 64)
        self.assertEqual([x.get("payload_bytes") for x in result["records"]],
                         [None, 4, 4])
        self.assertEqual(result["records"][2]["payload_offset"], 68)

    def test_repeated_identifiers_remain_separate(self):
        result = inspect_response_fixture(inline() * 2 + bytes(16))
        self.assertEqual(len(result["records"]), 2)

    def test_invalid_table_and_references(self):
        cases = [b"", inline(), inline() + bytes(15),
                 inline(0), inline() + bytes(16) + b"extra",
                 struct.pack(">IIQ", 1, 0xDEADBEEF, 0) + bytes(16),
                 reference(0x36182E83, -1, 0) + bytes(16),
                 reference(0x36182E83, 0, 100) + bytes(16),
                 reference(0x6E46752F, 0, 3) + bytes(16) + b"abc",
                 reference(0x7A4D534C, 0, 2) + bytes(16) + b"\0Z\0Y"]
        for data in cases:
            with self.subTest(data=data[:16]), self.assertRaises(ValueError):
                inspect_response_fixture(data)

    def test_gzip_integrity_truncation_members_and_expansion_limit(self):
        data = gzip.compress(inline() + bytes(16), mtime=0)
        corrupt = bytearray(data)
        corrupt[-8] ^= 1
        cases = [data[:-1], bytes(corrupt), data + data,
                 gzip.compress(bytes(MAX_BYTES + 1), mtime=0)]
        for value in cases:
            with self.subTest(length=len(value)), self.assertRaises(ValueError):
                inspect_response_fixture(value)


if __name__ == "__main__":
    unittest.main()
