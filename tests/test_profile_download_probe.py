import gzip
import struct
import unittest

from tools.scripts.profile_download_probe import (
    INVALID_PROFILE, build_download_probe, build_enumeration_probe,
)
from tools.scripts.service_fixture import (
    build_download_probe_routing_fixture, inspect_service_fixture,
)


class DownloadProbeTests(unittest.TestCase):
    def test_metadata_boundary_excludes_deliberately_invalid_stream(self):
        headers, body = build_download_probe()
        boundary = int(headers["VCFIELDLIST_SIZE"])
        self.assertEqual(int(headers["Content-Length"]), len(body))
        self.assertEqual(gzip.decompress(body[:boundary]),
                         struct.pack(">IIII", 0xE3920695, 0x1423ADD2,
                                     0x504521A8, 0)
                         + struct.pack(">IIQ", 0x53D25BE9, 0x3D9E5089,
                                       len(INVALID_PROFILE)) + bytes(16))
        self.assertEqual(body[boundary:], INVALID_PROFILE)
        self.assertFalse(INVALID_PROFILE.startswith((b'BNH"', b"EBNH")))
        self.assertNotIn("Content-Encoding", headers)

    def test_enumeration_announces_only_the_synthetic_content(self):
        raw = gzip.decompress(build_enumeration_probe())
        fields = [struct.unpack_from(">IIQ", raw, i) for i in (16, 32, 48)]
        self.assertEqual(fields, [
            (0xBCA73CB1, 0x3D9E5089, 1),
            (0x38144069, 0x3D9E5089, len(INVALID_PROFILE)),
            (0xCAB9AB81, 0x3D9E5089, 1),
        ])
        self.assertEqual(raw[64:], bytes(16))

    def test_catalog_has_exactly_three_traced_operations(self):
        data = build_download_probe_routing_fixture()
        report = inspect_service_fixture(data)
        self.assertEqual(report["service_count"], 3)
        self.assertEqual([struct.unpack_from(">I", data, p + 8)[0] for p in
                          report["fields"]["c493acfe"]["record_offsets"]],
                         [0x010A933A, 0x8C8B8BF4, 0xCA7A1109])
