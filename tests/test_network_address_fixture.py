import gzip
import struct
import unittest

from tools.scripts.network_address_fixture import (
    NetworkAddressParts, decode_network_address, encode_network_address,
)
from tools.scripts.response_fixture import inspect_response_fixture


class NetworkAddressFixtureTests(unittest.TestCase):
    def test_native_mixed_width_order_and_repeated_address_records(self):
        # The native decoder swaps 32, 16 and 16 bits independently; treating
        # the complete value as one swapped qword reverses component order.
        parts = NetworkAddressParts(0x01020304, 0x1122, 0x3344)
        record = encode_network_address(0x6CD5D4F9, parts)
        self.assertEqual(record.hex(), '6cd5d4f9320b919b0102030411223344')
        self.assertEqual(decode_network_address(record), (0x6CD5D4F9, parts))
        self.assertEqual(struct.pack('<IHH', *parts.__dict__.values()),
                         bytes.fromhex('0403020122114433'))
        report = inspect_response_fixture(gzip.compress(record * 2 + bytes(16)))
        self.assertEqual([r['kind'] for r in report['records']],
                         ['network-address', 'network-address'])
        self.assertNotIn('01020304', str(report))

    def test_rejects_wrong_type_width_and_truncation(self):
        parts = NetworkAddressParts(0, 0, 0)
        record = encode_network_address(1, parts)
        for data in (record[:-1], record + b'x', bytes(16),
                     struct.pack('>IIQ', 1, 0x3D9E5089, 1)):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode_network_address(data)
        for args in ((-1, 0, 0), (2**32, 0, 0), (0, 2**16, 0),
                     (0, 0, -1), (True, 0, 0), (0, 1.0, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                NetworkAddressParts(*args)
        for field in (0, -1, 2**32, True):
            with self.subTest(field=field), self.assertRaises(ValueError):
                encode_network_address(field, parts)


if __name__ == '__main__':
    unittest.main()
