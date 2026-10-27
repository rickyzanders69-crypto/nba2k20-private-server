import dataclasses
import struct
import unittest

from server.world.player_archive import (
    FIELD_COUNT, FIELD_LAYOUT, MAX_ARCHIVE_BYTES, NESTED_ARCHIVE_INDICES,
    PlayerArchive, encode_player_archive, decode_player_archive,
)
from server.world.object_packet import (
    OBJECT_DATA, PLAYER_OBJECT, WorldObjectPacket, encode_object_packet, decode_object_packet,
)


class PlayerArchiveTests(unittest.TestCase):
    def test_empty_complete_sparse_and_all_individual_fields(self):
        self.assertEqual(len(FIELD_LAYOUT),FIELD_COUNT)
        self.assertEqual(FIELD_COUNT,159)
        complete=tuple(bytes([i%127+1])*layout if isinstance(layout,int)
                       else (b'x'*2 if layout[0]==2 else b'nested-private')
                       for i,layout in enumerate(FIELD_LAYOUT))
        cases=[(None,)*159,complete,
               tuple(value if i%2 else None for i,value in enumerate(complete))]
        for i,value in enumerate(complete):
            fields=[None]*159;fields[i]=value;cases.append(tuple(fields))
        for fields in cases:
            archive=PlayerArchive(0x0102030405060708,0x8877665544332211,fields)
            encoded=encode_player_archive(archive)
            self.assertEqual(decode_player_archive(encoded),archive)
            packet=WorldObjectPacket(OBJECT_DATA,1,archive.object_id,PLAYER_OBJECT,encoded)
            self.assertEqual(decode_player_archive(decode_object_packet(encode_object_packet(packet)).payload),archive)
            self.assertNotIn('nested-private',repr(archive))
            self.assertNotIn('nested-private',str(archive.metadata()))

    def test_presence_bit_order_and_wide_character_count(self):
        fields=[None]*159;fields[0]=struct.pack('<Q',7);fields[158]=b'end'
        encoded=encode_player_archive(PlayerArchive(1,2,tuple(fields)))
        self.assertEqual(encoded[16:36],b'\x80'+bytes(18)+b'\x02')
        self.assertEqual(encoded[36:],struct.pack('<Q',7)+struct.pack('<I',3)+b'end')
        fields=[None]*159;fields[92]='Alex'.encode('utf-16-le')
        encoded=encode_player_archive(PlayerArchive(1,2,tuple(fields)))
        self.assertEqual(encoded[36:],struct.pack('<I',4)+'Alex'.encode('utf-16-le'))

    def test_length_boundaries_and_malformed_payloads(self):
        archive=PlayerArchive(1,2,(None,)*159)
        empty=encode_player_archive(archive)
        for invalid in (empty[:-1],empty+b'x',empty[:-1]+b'\1',bytes(MAX_ARCHIVE_BYTES+1)):
            with self.assertRaises(ValueError):decode_player_archive(invalid)
        for index,length in ((91,128),(92,40),(93,40),(158,256)):
            fields=[None]*159;fields[index]=bytes(length)
            encoded=encode_player_archive(dataclasses.replace(archive,fields=tuple(fields)))
            self.assertEqual(decode_player_archive(encoded).fields[index],bytes(length))
            with self.assertRaises(ValueError):decode_player_archive(encoded[:-1])
            fields[index]=bytes(length+2)
            with self.assertRaises(ValueError):encode_player_archive(dataclasses.replace(archive,fields=tuple(fields)))
        fields=[None]*159;fields[92]=b'x'
        with self.assertRaises(ValueError):encode_player_archive(dataclasses.replace(archive,fields=tuple(fields)))
        fields=[None]*159;fields[137]=b''
        encoded=encode_player_archive(dataclasses.replace(archive,fields=tuple(fields)))
        with self.assertRaises(ValueError):decode_player_archive(encoded[:36]+struct.pack('<I',0xffffffff))
        fields[137]=bytes(MAX_ARCHIVE_BYTES)
        with self.assertRaises(ValueError):encode_player_archive(dataclasses.replace(archive,fields=tuple(fields)))

    def test_private_nested_fields_are_preserved_without_claiming_decompression(self):
        self.assertEqual(len(NESTED_ARCHIVE_INDICES),37)
        fields=[None]*159;fields[94]=b'opaque-not-a-validated-compressed-archive'
        archive=PlayerArchive(1,2,tuple(fields))
        self.assertEqual(decode_player_archive(encode_player_archive(archive)),archive)
        self.assertEqual(archive.metadata(),{'kind':'player-archive','present_fields':1,'opaque_nested_fields':1})
        for fields in ((None,)*158,list(archive.fields)):
            with self.assertRaises(ValueError):encode_player_archive(dataclasses.replace(archive,fields=fields))
        for identity in (-1,2**64,True):
            with self.assertRaises(ValueError):encode_player_archive(dataclasses.replace(archive,object_id=identity))
