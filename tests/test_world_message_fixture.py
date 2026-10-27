import struct
import unittest

from tools.scripts.world_message_fixture import MAX_MESSAGE_BYTES, inspect_world_message


class WorldMessageFixtureTests(unittest.TestCase):
    def test_native_mixed_header_and_metadata_only(self):
        # HELLO is queued as an application request; this is an envelope
        # fixture, not a claim that a standalone HELLO frame is accepted.
        data = struct.pack('<IIQ', 24, 0x4CC2C3A9, 0x1020304050607080) + b'PRIVATE!'
        report = inspect_world_message(data)
        self.assertEqual(report, {'message_bytes': 24, 'packet_type': '4cc2c3a9',
                                 'sender_present': True, 'payload_bytes': 8})
        self.assertNotIn('PRIVATE', str(report))
        self.assertNotIn('1020304050607080', str(report))
        self.assertFalse(inspect_world_message(struct.pack('<IIQ', 16, 0, 0))['sender_present'])

    def test_rejects_wrong_endianness_truncation_concatenation_and_oversize(self):
        frame = struct.pack('<IIQ', 24, 1, 1) + bytes(8)
        cases = (frame[:-1], frame + frame, struct.pack('>IIQ', 24, 1, 1) + bytes(8),
                 bytes(15), struct.pack('<IIQ', 0, 1, 1),
                 struct.pack('<IIQ', MAX_MESSAGE_BYTES + 1, 1, 1) + bytes(MAX_MESSAGE_BYTES - 15))
        for data in cases:
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                inspect_world_message(data)
        bounded = struct.pack('<IIQ', MAX_MESSAGE_BYTES, 1, 1) + bytes(MAX_MESSAGE_BYTES - 16)
        self.assertEqual(inspect_world_message(bounded)['message_bytes'], MAX_MESSAGE_BYTES)


if __name__ == '__main__':
    unittest.main()
