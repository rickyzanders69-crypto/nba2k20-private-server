import dataclasses
import struct
import unittest

from server.world.world_archive import WorldArchive, FIELD_WIDTHS, encode_world_archive, decode_world_archive
from server.world.object_packet import WorldObjectPacket, WORLD_OBJECT, OBJECT_DATA, encode_object_packet, decode_object_packet


class WorldArchiveTests(unittest.TestCase):
    def test_sparse_full_empty_and_byte_buffer_boundaries(self):
        for blob in (b'', b'local-world', bytes(128)):
            fields=tuple(blob if width is None else bytes([index+1])*width
                         for index,width in enumerate(FIELD_WIDTHS))
            for values in (fields, (None,)*13,
                           tuple(value if i%2 else None for i,value in enumerate(fields))):
                archive=WorldArchive(0x0102030405060708,0x8877665544332211,values)
                encoded=encode_world_archive(archive)
                self.assertEqual(decode_world_archive(encoded),archive)
                packet=WorldObjectPacket(OBJECT_DATA,1,archive.object_id,WORLD_OBJECT,encoded)
                self.assertEqual(decode_world_archive(decode_object_packet(encode_object_packet(packet)).payload),archive)
                self.assertNotIn('local-world',repr(archive))

    def test_presence_order_and_raw_widths(self):
        fields=[None]*13;fields[0]=bytes.fromhex('11223344');fields[12]=bytes.fromhex('55667788')
        encoded=encode_world_archive(WorldArchive(1,2,tuple(fields)))
        self.assertEqual(encoded[16:18],bytes.fromhex('8008'))
        self.assertEqual(encoded[18:],bytes.fromhex('1122334455667788'))
        fields=[None]*13;fields[10]=b'abc'
        encoded=encode_world_archive(WorldArchive(1,2,tuple(fields)))
        self.assertEqual(encoded[16:],bytes.fromhex('002003000000616263'))

    def test_malformed_fields_and_trailing_data(self):
        archive=WorldArchive(1,2,(None,)*13)
        valid=encode_world_archive(archive)
        for invalid in (valid[:17],valid+b'x',valid[:17]+b'\1',
                        struct.pack('>QQH',1,2,0x20)+struct.pack('<I',129)+bytes(129),
                        struct.pack('>QQH',1,2,0x8000)+b'abc'):
            with self.assertRaises(ValueError):decode_world_archive(invalid)
        for fields in ((b'x',)+(None,)*12, (None,)*12,
                       (None,)*10+(bytes(129),None,None)):
            with self.assertRaises(ValueError):encode_world_archive(dataclasses.replace(archive,fields=fields))
        for value in (-1,2**64,True):
            with self.assertRaises(ValueError):encode_world_archive(dataclasses.replace(archive,object_id=value))
