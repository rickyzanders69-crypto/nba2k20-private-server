import dataclasses
import gzip
import struct
import unittest
import zlib

from server.world.hello import HELLO
from server.world.schema import PLAYER_SCHEMA_FINGERPRINT
from server.world.object_packet import PLAYER_OBJECT
from server.world.player_archive import PlayerArchive, encode_player_archive
from server.world.player_hello import decode_player_hello_seed


def fixture(player,metadata=b'PRIVATE CONNECTION DATA',*,wrap=False,
            outer_id=None,object_type=PLAYER_OBJECT,records=None,version=PLAYER_SCHEMA_FINGERPRINT):
    archive=encode_player_archive(player)
    if records is None:
        records=(struct.pack('>IIii',0x9b661ed7,0x36182e83,0,len(archive))+
                 struct.pack('>IIii',0x214b1e0a,0x36182e83,len(archive),len(metadata)))
    container=records+bytes(16)+archive+metadata
    if wrap:container=gzip.compress(container,mtime=0)
    body=struct.pack('>QQIIH',7,player.object_id if outer_id is None else outer_id,
                     object_type,version,len(container))+container
    return struct.pack('<IIQ',16+len(body),HELLO,13)+body


class PlayerHelloTests(unittest.TestCase):
    def setUp(self):
        fields=[None]*159
        fields[0]=struct.pack('<Q',42)
        fields[94]=zlib.compress(bytes(range(96)))
        self.player=PlayerArchive(17,23,tuple(fields))

    def test_native_container_preserves_snapshot_and_separate_metadata(self):
        for wrap in (False,True):
            seed=decode_player_hello_seed(fixture(self.player,wrap=wrap),42)
            self.assertEqual(seed.player,self.player)
            self.assertEqual(seed.connection_metadata,b'PRIVATE CONNECTION DATA')
            self.assertEqual(seed.decoded_nested,((94,bytes(range(96))),))
            self.assertEqual(seed.hello.request_id,7)
            self.assertNotIn('PRIVATE',repr(seed))
            self.assertEqual(seed.metadata(),{'kind':'player-hello-seed',
                'present_player_fields':2,'decoded_nested_fields':1,
                'connection_metadata_bytes':23})

    def test_schema_is_distinct_from_revision(self):
        seed=decode_player_hello_seed(fixture(self.player,version=0x92c3ee4d),42)
        self.assertEqual(seed.player.revision,23)
        self.assertEqual(seed.hello.schema_fingerprint,PLAYER_SCHEMA_FINGERPRINT)
        for version in (0,1,23,0xffffffff,0x6d3c11b2):
            with self.assertRaises(ValueError):
                decode_player_hello_seed(fixture(self.player,version=version),42)

    def test_native_hello_zero_filled_capacity_is_explicit_and_bounded(self):
        archive=encode_player_archive(self.player)
        def padded_message(size,tail=0):
            padded=archive+bytes(size-len(archive)-1)+bytes([tail])
            records=struct.pack('>IIii',0x9b661ed7,0x36182e83,0,len(padded))
            records+=struct.pack('>IIii',0x214b1e0a,0x36182e83,len(padded),0)
            container=records+bytes(16)+padded
            body=struct.pack('>QQIIH',7,self.player.object_id,PLAYER_OBJECT,0x92c3ee4d,len(container))+container
            return struct.pack('<IIQ',16+len(body),HELLO,13)+body
        self.assertEqual(decode_player_hello_seed(padded_message(2048),42).player,self.player)
        for size,tail in ((2047,0),(2049,0),(2048,1)):
            with self.assertRaises(ValueError):decode_player_hello_seed(padded_message(size,tail),42)

    def test_user_and_object_identity_must_match(self):
        for expected in (0,41,True,-1,2**64):
            with self.assertRaises(ValueError):decode_player_hello_seed(fixture(self.player),expected)
        with self.assertRaises(ValueError):decode_player_hello_seed(fixture(self.player,outer_id=18),42)
        with self.assertRaises(ValueError):decode_player_hello_seed(fixture(self.player,object_type=1),42)
        fields=list(self.player.fields);fields[0]=None
        with self.assertRaises(ValueError):decode_player_hello_seed(fixture(dataclasses.replace(self.player,fields=tuple(fields))),42)

    def test_duplicate_unknown_and_wrong_type_container_fields(self):
        for field,marker in ((0x9b661ed7,0x36182e83),(0x11223344,0x36182e83),
                             (0x214b1e0a,0x3d9e5089)):
            archive=encode_player_archive(self.player)
            records=(struct.pack('>IIii',0x9b661ed7,0x36182e83,0,len(archive))+
                     struct.pack('>IIii',field,marker,0,0))
            with self.assertRaises(ValueError):decode_player_hello_seed(fixture(self.player,records=records),42)

    def test_nested_corruption_and_bad_container_reference_rejected(self):
        fields=list(self.player.fields)
        for payload in (b'bad',zlib.compress(bytes(97)),zlib.compress(b'abc')+b'x'):
            fields[94]=payload
            with self.assertRaises(ValueError):decode_player_hello_seed(fixture(dataclasses.replace(self.player,fields=tuple(fields))),42)
        records=(struct.pack('>IIii',0x9b661ed7,0x36182e83,0x7fffffff,1)+
                 struct.pack('>IIii',0x214b1e0a,0x36182e83,0,0))
        with self.assertRaises(ValueError):decode_player_hello_seed(fixture(self.player,records=records),42)
