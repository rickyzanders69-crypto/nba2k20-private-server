import gzip
import struct
import unittest

from server.stores.consumable_prices import NativeConsumablePrices, field
from tools.scripts.response_fixture import inspect_response_fixture


def item(index, identity):
    # The PC writer leaves the unused identifier padding uninitialized.
    return struct.pack('>IIII', field(f'ITEM_{index}'), 0x1423ADD2, identity, 0x12345678)


class ConsumablePriceTests(unittest.TestCase):
    def setUp(self):
        self.prices = NativeConsumablePrices({123: 200, 456: 1500})

    def test_native_unordered_identifiers_and_gzip(self):
        request = item(1, 456) + item(0, 123) + bytes(16)
        response = self.prices.response(gzip.compress(request))
        report = inspect_response_fixture(response)
        self.assertEqual(len(report['records']), 7)
        raw = gzip.decompress(response)
        self.assertEqual(struct.unpack_from('>I', raw, 24)[0], 123)
        self.assertEqual(struct.unpack_from('>Q', raw, 40)[0], 200)
        self.assertEqual(struct.unpack_from('>Q', raw, 88)[0], 1500)

    def test_reject_unknown_duplicate_and_noncontiguous_fields(self):
        for request in [item(0, 999), item(0, 123) + item(1, 123),
                        item(1, 123), item(0, 123) + item(0, 456), b'']:
            with self.assertRaises(ValueError):
                self.prices.response(request + bytes(16))

    def test_reject_wrong_type_and_trailing_payload(self):
        request = struct.pack('>IIQ', field('ITEM_0'), 0x3D9E5089, 123) + bytes(16)
        with self.assertRaises(ValueError):
            self.prices.response(request)
        with self.assertRaises(ValueError):
            self.prices.response(item(0, 123) + bytes(17))
