import unittest

from tools.scripts.profile_bits import pack_unsigned, unpack_unsigned


class ProfileBitTests(unittest.TestCase):
    def test_independent_msb_cross_byte_vector(self):
        # 101 | 10011 | 1010 => 10110011 10100000.
        fields = [(5, 3), (19, 5), (10, 4)]
        self.assertEqual(pack_unsigned(fields, bit_order="msb"), b"\xb3\xa0")
        self.assertEqual(unpack_unsigned(b"\xb3\xa0", [3, 5, 4],
                                         bit_order="msb"), [5, 19, 10])

    def test_independent_lsb_cross_byte_vector(self):
        self.assertEqual(pack_unsigned([(5, 3), (19, 5), (10, 4)],
                                       bit_order="lsb"), b"\x9d\x0a")
        self.assertEqual(unpack_unsigned(b"\x9d\x0a", [3, 5, 4],
                                         bit_order="lsb"), [5, 19, 10])

    def test_full_width_order_and_unaligned_read(self):
        self.assertEqual(pack_unsigned([(0x0123456789ABCDEF, 64)],
                                       bit_order="msb"), bytes.fromhex("0123456789abcdef"))
        self.assertEqual(pack_unsigned([(0x0123456789ABCDEF, 64)],
                                       bit_order="lsb"), bytes.fromhex("efcdab8967452301"))
        self.assertEqual(unpack_unsigned(b"\xff\xff", [1, 15],
                                         bit_order="msb"), [1, 32767])

    def test_invalid_inputs_are_rejected(self):
        for width in (0, 65, -1, True):
            with self.assertRaises(ValueError):
                pack_unsigned([(0, width)], bit_order="msb")
        for value in (-1, 8, True):
            with self.assertRaises(ValueError):
                pack_unsigned([(value, 3)], bit_order="lsb")
        with self.assertRaises(ValueError):
            unpack_unsigned(b"\0", [9], bit_order="msb")
        with self.assertRaises(ValueError):
            pack_unsigned([], bit_order="guess")
