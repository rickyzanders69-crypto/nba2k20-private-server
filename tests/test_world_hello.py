import struct
import unittest

from server.world.hello import HELLO, decode_world_hello
from server.world.request_ack import encode_decoded_request_ack, decode_request_ack_payload


def fixture(payload=b'PRIVATE PLAYER DATA', *, request=0x0102030405060708):
    body = struct.pack('>QQIIH', request, 0x1122334455667788,
                       0xAABBCCDD, 0x12345678, len(payload)) + payload
    return struct.pack('<IIQ', 16 + len(body), HELLO, 0x8877665544332211) + body


class WorldHelloTests(unittest.TestCase):
    def test_native_layout_to_ack_preserves_full_correlation_id(self):
        message = fixture()
        hello = decode_world_hello(message)
        self.assertEqual(hello.request_id, 0x0102030405060708)
        self.assertEqual(hello.object_id, 0x1122334455667788)
        self.assertEqual(hello.object_type, 0xAABBCCDD)
        self.assertEqual(hello.object_version, 0x12345678)
        self.assertEqual(hello.payload, b'PRIVATE PLAYER DATA')
        ack = encode_decoded_request_ack(hello.request_id, 1)
        self.assertEqual(decode_request_ack_payload(ack[16:]), hello.request_id)
        self.assertEqual(hello.metadata(), {'kind':'world-hello', 'payload_bytes':19,
                                         'sender_present':True, 'object_present':True})
        self.assertNotIn('PRIVATE', repr(hello))
        self.assertNotIn('1122334455667788', str(hello.metadata()))

    def test_rejects_truncation_extra_data_wrong_packet_and_payload_length(self):
        message = fixture()
        bad_type = bytearray(message);struct.pack_into('<I', bad_type, 4, 0xC2FF842B)
        bad_size = bytearray(message);struct.pack_into('>H', bad_size, 40, 1)
        wrong_order = bytearray(message);wrong_order[:4] = struct.pack('>I', len(message))
        for data in (message[:41], message[:-1], message + b'x', message + message,
                     bad_type, bad_size, wrong_order):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                decode_world_hello(data)

    def test_payload_width_boundary_and_zero_id_are_preserved(self):
        self.assertEqual(len(decode_world_hello(fixture(bytes(65535))).payload), 65535)
        self.assertEqual(decode_world_hello(fixture(b'',request=0)).request_id,0)
        oversized = fixture(bytes(65535)) + b'x'
        with self.assertRaises(ValueError):decode_world_hello(oversized)


if __name__ == '__main__':
    unittest.main()
