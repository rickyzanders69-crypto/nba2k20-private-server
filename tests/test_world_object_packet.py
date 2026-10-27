import dataclasses
import struct
import unittest

from server.world.object_packet import (
    OBJECT_DATA, OBJECT_UPDATE, PLAYER_OBJECT, WORLD_OBJECT,
    MAX_FULL_OBJECT_BYTES, WorldObjectPacket, encode_object_packet, decode_object_packet,
)
from server.world.relay_packet import RelayPacket, encode_relay_packet, decode_client_receive


class WorldObjectPacketTests(unittest.TestCase):
    def test_full_object_and_update_use_different_length_widths(self):
        for kind, header in ((OBJECT_DATA, '>QII'), (OBJECT_UPDATE, '>QIH')):
            packet = WorldObjectPacket(kind, 0x0102030405060708,
                                       0x8877665544332211, PLAYER_OBJECT, b'private')
            message = encode_object_packet(packet)
            self.assertEqual(message[16:], struct.pack(header, packet.object_id,
                                                      PLAYER_OBJECT, 7)+b'private')
            self.assertEqual(decode_object_packet(message), packet)
            relay = encode_relay_packet(RelayPacket(3, 0, 17, 23, message))
            self.assertEqual(decode_object_packet(decode_client_receive(relay,17)), packet)
            self.assertNotIn('private', repr(packet))
            self.assertEqual(packet.metadata()['payload_bytes'], 7)

    def test_rejects_partial_extra_wrong_order_and_wrong_kind(self):
        for kind in (OBJECT_DATA, OBJECT_UPDATE):
            message = encode_object_packet(WorldObjectPacket(kind, 1, 2, WORLD_OBJECT, b'abc'))
            wrong_kind=bytearray(message); struct.pack_into('<I',wrong_kind,4,0xc1446436)
            wrong_order=bytearray(message); wrong_order[:4]=struct.pack('>I',len(message))
            wrong_payload=bytearray(message); wrong_payload[-4] ^= 1
            for bad in (message[:15],message[:28],message[:-1],message+b'x',
                        message+message,wrong_kind,wrong_order,wrong_payload):
                with self.assertRaises(ValueError): decode_object_packet(bad)

    def test_size_boundaries_and_field_widths(self):
        for kind,limit in ((OBJECT_DATA,MAX_FULL_OBJECT_BYTES),(OBJECT_UPDATE,65535)):
            packet=WorldObjectPacket(kind,2**64-1,2**64-1,2**32-1,bytes(limit))
            self.assertEqual(decode_object_packet(encode_object_packet(packet)),packet)
            with self.assertRaises(ValueError):
                encode_object_packet(dataclasses.replace(packet,payload=bytes(limit+1)))
            for fields in ({'sender_machine_id':True},{'object_id':-1},{'object_type':2**32},
                           {'kind':1},{'payload':bytearray()}):
                with self.assertRaises(ValueError): encode_object_packet(dataclasses.replace(packet,**fields))
