"""Bounded consumable price reply for native service 5978B00C.

The PC request builder at 1330420 writes ITEM_n identifiers. Its callback at
1330510 reads ITEM_n, FINAL_PRICE_n and PRICE_n. This adapter is not enabled
by default; the operator must provide reviewed native product IDs and prices.
"""
import gzip
import struct
import zlib
from types import MappingProxyType

from tools.scripts.profile_sync_fixture import qword, result_records
from tools.scripts.response_fixture import _unwrap, inspect_response_fixture


def field(name):
    return zlib.crc32(name.encode('ascii'))


class NativeConsumablePrices:
    def __init__(self, prices):
        if not isinstance(prices, dict) or not 1 <= len(prices) <= 64:
            raise ValueError('invalid boost prices')
        if any(type(identity) is not int or not 0 < identity < 2**32
               or type(price) is not int or not 0 <= price <= 1000000
               for identity, price in prices.items()):
            raise ValueError('invalid boost price entry')
        self.prices = MappingProxyType(dict(prices))

    def response(self, request):
        if len(request) > 4096:
            raise ValueError('boost price request exceeds bound')
        raw, _ = _unwrap(request)
        if len(raw) > 4096:
            raise ValueError('boost price request exceeds bound')
        report = inspect_response_fixture(raw)
        records = report['records']
        if not 1 <= len(records) <= 64 or len(raw) != (len(records) + 1) * 16:
            raise ValueError('invalid boost price framing')
        indexed = {}
        expected = {field(f'ITEM_{index}'): index for index in range(len(records))}
        for offset, record in enumerate(records):
            key = int(record['field_id'], 16)
            if key not in expected or key in indexed or record['kind'] != 'identifier-dword':
                raise ValueError('invalid boost price fields')
            identity = struct.unpack_from('>I', raw, offset * 16 + 8)[0]
            if identity not in self.prices or identity in indexed.values():
                raise ValueError('unknown or duplicate boost item')
            indexed[key] = identity
        output = result_records()
        for index in range(len(records)):
            identity = indexed[field(f'ITEM_{index}')]
            output += struct.pack('>IIII', field(f'ITEM_{index}'), 0x1423ADD2, identity, 0)
            output += qword(field(f'FINAL_PRICE_{index}'), self.prices[identity])
            output += qword(field(f'PRICE_{index}'), self.prices[identity])
        return gzip.compress(output + bytes(16), mtime=0)
