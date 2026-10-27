import dataclasses
import struct
import unittest

from server.world.hello import decode_world_hello, HELLO
from server.world.relay_packet import (
    RelayPacket, decode_client_receive, decode_relay_packet, encode_relay_packet,
)


class RelayPacketTests(unittest.TestCase):
    def test_relay_delivers_complete_native_hello(self):
        body = struct.pack('>QQIIH', 7, 8, 9, 10, 3) + b'abc'
        hello = struct.pack('<IIQ', 16+len(body), HELLO, 11) + body
        packet = RelayPacket(3, 0, 0x1234, 0xaabbccdd, hello)
        encoded = encode_relay_packet(packet)
        self.assertEqual(encoded[:8], struct.pack('>II', 0x60000000 | (len(encoded)<<16) | 0x1234, 0xaabbccdd))
        delivered = decode_client_receive(encoded, 0x1234)
        self.assertEqual(decode_world_hello(delivered).request_id, 7)
        self.assertEqual(decode_relay_packet(encoded), packet)

    def test_native_broadcast_flags_must_be_cleared_for_client_delivery(self):
        for kind in (3, 4):
            for flags in range(4):
                packet = RelayPacket(kind, flags, 17, 23, b'message')
                encoded = encode_relay_packet(packet)
                self.assertEqual(decode_relay_packet(encoded), packet)
                if flags:
                    with self.assertRaises(ValueError): decode_client_receive(encoded, 17)
                else:
                    self.assertEqual(decode_client_receive(encoded, 17), b'message')
                with self.assertRaises(ValueError): decode_client_receive(encoded, 18)

    def test_size_and_header_defects(self):
        packet = RelayPacket(4, 0, 65535, 2**32-1, bytes(2039))
        encoded = encode_relay_packet(packet)
        self.assertEqual(len(encoded), 2047)
        self.assertEqual(decode_relay_packet(encoded), packet)
        for data in (b'', encoded[:7], encoded[:-1], encoded+b'x', encoded*2,
                     struct.pack('>II', (2<<29)|(8<<16), 0)):
            with self.assertRaises(ValueError): decode_relay_packet(data)
        for fields in ({'payload':bytes(2040)}, {'kind':2}, {'kind':True},
                       {'flags':4}, {'channel':65536}, {'session_word':-1}):
            with self.assertRaises(ValueError):
                encode_relay_packet(dataclasses.replace(packet, **fields))
