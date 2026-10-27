import dataclasses
import struct
import unittest

from server.world.relay_admission import (
    RelayAdmission, admit_connect, decode_connect_request,
    encode_connect_reply, encode_connect_request,
)


class RelayAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.admission = RelayAdmission(0x1234, 0xaabbccdd,
                                        bytes(range(16)), 0x0102030405060708)

    def test_admission_matches_native_connection_reply(self):
        request = encode_connect_request(self.admission)
        self.assertEqual(request[:8], bytes.fromhex('00201234aabbccdd'))
        self.assertEqual(decode_connect_request(request), self.admission)
        reply = admit_connect(request, self.admission)
        self.assertEqual(reply, bytes.fromhex(
            '2014123400000000000000000102030405060708'))
        self.assertEqual(admit_connect(request, self.admission), reply)

    def test_all_credential_mismatches_are_rejected(self):
        for fields in ({'channel': 1}, {'session_word': 1}, {'token': bytes(16)},
                       {'match_id': 1}):
            other = dataclasses.replace(self.admission, **fields)
            self.assertIsNone(admit_connect(encode_connect_request(other), self.admission))

    def test_rejects_wrong_lengths_types_flags_and_embedded_lengths(self):
        request = encode_connect_request(self.admission)
        for invalid in (b'', request[:-1], request+b'x', request*2,
                        encode_connect_reply(self.admission)):
            self.assertIsNone(admit_connect(invalid, self.admission))
        for bit in (16, 21, 27, 28, 29, 30, 31):
            packet = struct.pack('>I', struct.unpack_from('>I', request)[0] ^ (1 << bit)) + request[4:]
            self.assertIsNone(admit_connect(packet, self.admission))

    def test_width_boundaries_and_private_repr(self):
        for value in (RelayAdmission(0, 0, bytes(16), 0),
                      RelayAdmission(65535, 2**32-1, b'X'*16, 2**64-1)):
            self.assertEqual(decode_connect_request(encode_connect_request(value)), value)
        for fields in ({'channel': -1}, {'channel': 65536}, {'session_word': 2**32},
                       {'match_id': 2**64}, {'token': b'x'}, {'channel': True}):
            with self.assertRaises(ValueError):
                dataclasses.replace(self.admission, **fields)
        self.assertNotIn('aabbccdd', repr(self.admission))
        self.assertNotIn('token=', repr(self.admission))


if __name__ == '__main__':
    unittest.main()
