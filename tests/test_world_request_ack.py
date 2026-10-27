import struct
import unittest

from server.world.request_ack import (decode_request_ack_payload,
    encode_decoded_request_ack, encode_request_ack_payload)
from tools.scripts.world_message_fixture import inspect_world_message


class WorldRequestAckTests(unittest.TestCase):
    def test_mixed_byte_orders_preserve_request_correlation(self):
        request = 0x0102030405060708
        frame = encode_decoded_request_ack(request, 0x1122334455667788)
        self.assertEqual(frame.hex(),
                         '180000002b84ffc288776655443322110102030405060708')
        self.assertEqual(inspect_world_message(frame)['packet_type'], 'c2ff842b')
        self.assertEqual(decode_request_ack_payload(frame[16:]), request)
        # Whole-frame or whole-payload byte reversal would acknowledge a
        # different pending request, despite preserving its eight-byte width.
        self.assertNotEqual(decode_request_ack_payload(frame[16:][::-1]), request)

    def test_full_qword_ids_and_rejects_malformed_payloads(self):
        for value in (0, 2**32 + 1, 2**64 - 1):
            self.assertEqual(decode_request_ack_payload(encode_request_ack_payload(value)), value)
        for payload in (bytes(7), bytes(9), bytes(16), b''):
            with self.subTest(length=len(payload)), self.assertRaises(ValueError):
                decode_request_ack_payload(payload)
        for bad in (-1, 2**64, True, 1.5, '1'):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                encode_request_ack_payload(bad)
            with self.subTest(sender=bad), self.assertRaises(ValueError):
                encode_decoded_request_ack(1, bad)


if __name__ == '__main__':
    unittest.main()
