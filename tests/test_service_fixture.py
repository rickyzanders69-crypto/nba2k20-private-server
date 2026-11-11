import gzip
import struct
import unittest

from tools.scripts.service_fixture import MAX_SERVICES, inspect_service_fixture


# Explicit binary records rather than using an encoder from the implementation.
FIELDS = (0xC493ACFE, 0x12BBF3AB, 0x0EF32000, 0xA78A16C7, 0x8BBC3F05)


def fixture(rows=2, column_order=False, text=b"LOCAL-ONLY\0"):
    order = [(field, row) for row in range(rows) for field in FIELDS]
    if column_order:
        order = [(field, row) for field in FIELDS for row in range(rows)]
    records, payload = [], bytearray()
    for field, row in order:
        if field in (0x12BBF3AB, 0xA78A16C7):
            records.append(struct.pack(">IIii", field, 0x6E46752F,
                                       len(payload), len(text)))
            payload.extend(text)
        else:
            records.append(struct.pack(">IIII", field, 0x1423ADD2, row + 1, 0))
    return b"".join(records) + bytes(16) + payload


class ServiceFixtureTests(unittest.TestCase):
    def test_duplicate_upload_route_is_rejected_before_login(self):
        from tools.scripts.service_fixture import _build_entries
        with self.assertRaisesRegex(ValueError, "duplicate service identifier"):
            _build_entries(((0x8290B650, b"/research/userdata-upload"),
                            (0x8290B650, b"/research/tattoo-image-upload-probe")))

    def test_account_sync_catalog_routes_only_the_two_traced_operations(self):
        from tools.scripts.service_fixture import build_account_sync_routing_fixture
        data = build_account_sync_routing_fixture()
        report = inspect_service_fixture(data)
        self.assertEqual(report["service_count"], 2)
        offsets = report["fields"]["c493acfe"]["record_offsets"]
        self.assertEqual([struct.unpack_from(">I", data, offset + 8)[0]
                          for offset in offsets], [0x010A933A, 0x8C8B8BF4])
        payload = 11 * 16  # Ten field records and one terminator.
        routes = []
        for offset in report["fields"]["12bbf3ab"]["record_offsets"]:
            start, length = struct.unpack_from(">ii", data, offset + 8)
            routes.append(data[payload + start:payload + start + length])
        self.assertEqual(routes, [
            b"http://127.0.0.1:20218/research/account-data\0",
            b"http://127.0.0.1:20218/research/userdata-enumerate\0",
        ])

    def test_interleaved_and_column_records_keep_per_field_order(self):
        row_report = inspect_service_fixture(fixture())
        column_report = inspect_service_fixture(fixture(column_order=True))
        self.assertEqual(row_report["service_count"], 2)
        self.assertEqual(column_report["service_count"], 2)
        self.assertEqual(row_report["fields"]["c493acfe"]["record_offsets"], [0, 80])
        self.assertEqual(column_report["fields"]["c493acfe"]["record_offsets"], [0, 16])
        self.assertEqual(row_report["fields"]["12bbf3ab"]["record_offsets"], [16, 96])

    def test_payload_values_are_excluded_and_gzip_is_equivalent(self):
        data = fixture(text=b"SECRET-123\0")
        changed = fixture(text=b"OTHER--456\0")
        raw = inspect_service_fixture(data)
        self.assertEqual(raw, inspect_service_fixture(changed))
        self.assertNotIn("SECRET", str(raw))
        self.assertEqual(inspect_service_fixture(gzip.compress(data, mtime=0)),
                         {**raw, "wrapper": "gzip"})

    def test_missing_ragged_wrong_type_and_extra_fields_rejected(self):
        data = fixture()
        # Remove a record while retaining the unchanged payload area/references.
        missing = fixture(rows=1)[16:]
        ragged = data[16:]
        wrong_type = bytearray(data)
        struct.pack_into(">I", wrong_type, 4, 0x6314DB26)
        extra = struct.pack(">IIII", 99, 0x1423ADD2, 1, 0) + data
        for value in (bytes(16), missing, ragged, bytes(wrong_type), extra):
            with self.subTest(size=len(value)), self.assertRaises(ValueError):
                inspect_service_fixture(value)

    def test_count_limit_and_underlying_reference_bounds(self):
        self.assertEqual(inspect_service_fixture(fixture(rows=MAX_SERVICES))
                         ["service_count"], MAX_SERVICES)
        with self.assertRaises(ValueError):
            inspect_service_fixture(fixture(rows=MAX_SERVICES + 1))
        invalid = bytearray(fixture())
        struct.pack_into(">i", invalid, 24, 0x7FFFFFFF)
        with self.assertRaises(ValueError):
            inspect_service_fixture(bytes(invalid))


if __name__ == "__main__":
    unittest.main()
