import gzip
import unittest
import zlib

from server.world.player_archive import NESTED_ARCHIVE_INDICES
from server.world.player_nested import NESTED_CAPACITIES, decompress_nested_player_field


class PlayerNestedTests(unittest.TestCase):
    def test_all_native_capacities_and_zero_length_skip(self):
        self.assertEqual(set(NESTED_CAPACITIES),set(NESTED_ARCHIVE_INDICES))
        for index,capacity in NESTED_CAPACITIES.items():
            self.assertIsNone(decompress_nested_player_field(index,b''))
            for value in (b'',b'private appearance',bytes(capacity)):
                self.assertEqual(decompress_nested_player_field(index,zlib.compress(value)),value)
            with self.assertRaises(ValueError):
                decompress_nested_player_field(index,zlib.compress(bytes(capacity+1)))

    def test_rejects_truncated_corrupt_trailing_and_wrong_wrappers(self):
        value=b'private appearance'
        encoded=zlib.compress(value)
        raw=zlib.compressobj(wbits=-15)
        raw_bytes=raw.compress(value)+raw.flush()
        broken=bytearray(encoded);broken[-1]^=1
        for data in (encoded[:-1],encoded+b'x',encoded+encoded,bytes(broken),
                     gzip.compress(value),raw_bytes,b'not a zlib stream'):
            with self.assertRaises(ValueError):decompress_nested_player_field(94,data)

    def test_expansion_bound_applies_before_large_output_allocation(self):
        bomb=zlib.compress(bytes(1024*1024))
        with self.assertRaises(ValueError):decompress_nested_player_field(94,bomb)
        for index in (-1,0,93,99,True):
            with self.assertRaises(ValueError):decompress_nested_player_field(index,bomb)
        with self.assertRaises(ValueError):decompress_nested_player_field(94,bytearray())
