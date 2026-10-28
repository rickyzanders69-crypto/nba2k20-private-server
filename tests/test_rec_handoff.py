import struct
import unittest
from server.world.hello import ENVELOPE
from server.world.rec_handoff import encode_rec_handoff,CHANGE_SERVER,CONNECT_SUBTYPE
from server.world.rec_lobby import PROAM_WALKON


class RecHandoffTests(unittest.TestCase):
    def test_native_connection_configuration_offsets_and_full_qword_match(self):
        uri='ws://127.0.0.1:1234/comms/synthetic'
        for match in (1,2**32+3,2**63-1):
            packet=encode_rec_handoff(match_id=match,endpoint=uri,matchmaking_type=0xef69ed2a,
                                      platform=0x7eaa956a,region='TEST')
            self.assertEqual(ENVELOPE.unpack_from(packet),(len(packet),CHANGE_SERVER,0))
            body=packet[16:]
            self.assertEqual(struct.unpack_from('>I',body)[0],CONNECT_SUBTYPE)
            self.assertEqual(struct.unpack_from('>Q',body,4)[0],match)
            for offset,value in ((0x1c,PROAM_WALKON),(0x24,PROAM_WALKON),
                                 (0xb8,0xef69ed2a),(0x28,0x7eaa956a)):
                self.assertEqual(struct.unpack_from('>I',body,offset)[0],value)
            self.assertEqual(body[0x2c:0x31],b'TEST\0')
            self.assertEqual(body[0xe8:0xea],bytes(2))
            self.assertEqual(body[0xea:],uri.encode()+b'\0')

    def test_refuses_invalid_id_remote_destination_and_overlapping_strings(self):
        options=dict(match_id=42,endpoint='ws://127.0.0.1:1234/comms/test',matchmaking_type=1,platform=1)
        for extra in ({'match_id':0},{'match_id':True},{'platform':2**32},{'region':'x'*128},
                      {'region':'x\0y'},{'endpoint':'ws://example.com/comms/test'},
                      {'endpoint':'ws://127.0.0.1:1234/comms/test?token=x'},
                      {'endpoint':'ws://127.0.0.1:1234/comms/'+'x'*1024}):
            with self.assertRaises(ValueError):encode_rec_handoff(**(options|extra))
