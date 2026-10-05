import struct
import unittest

from tools.scripts.scalar_fixture import inspect_fixture


class ScalarFixtureTests(unittest.TestCase):
    def test_big_endian_ids_and_markers_without_values(self):
        data = struct.pack(">IIQ", 0x01020304, 0x3D9E5089, 42)
        data += struct.pack(">IIq", 0, 0x39132C3B, -2) + bytes(16)
        self.assertEqual(inspect_fixture(data), [
            {"offset": 0, "field_id": "01020304", "kind": "unsigned-like"},
            {"offset": 16, "field_id": "00000000", "kind": "signed-like"},
        ])

    def test_empty_collection(self):
        self.assertEqual(inspect_fixture(bytes(16)), [])

    def test_reject_truncation_unknown_marker_and_missing_terminator(self):
        scalar = struct.pack(">IIQ", 1, 0x3D9E5089, 0)
        cases = [b"", scalar[:-1], scalar,
                 struct.pack(">IIQ", 1, 0xDEADBEEF, 0) + bytes(16),
                 bytes(16) + scalar, bytes(1024 * 1024 + 16)]
        for data in cases:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                inspect_fixture(data)


if __name__ == "__main__":
    unittest.main()
