import struct
import unittest
from server.world.hello import ENVELOPE
from server.world.match_sync import MATCH_SYNC,match_sync_reply,MatchSyncSession
from tools.scripts.profile_sync_fixture import qword,result_records


class MatchSyncTests(unittest.TestCase):
    def test_incremental_update_requires_prior_registration_and_assigned_context(self):
        session=MatchSyncSession(match_id=42,user_id=101,machine_id=13,
                                response_body=result_records()+bytes(16))
        body=qword(0xd4c0767a,42)+bytes(16)
        packet=ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body
        with self.assertRaises(ValueError):session(packet)
        self.assertFalse(session.registered)
        self.assertIsInstance(session(self.message),bytes)
        self.assertIsInstance(session(packet),bytes)
        with self.assertRaises(ValueError):
            session(ENVELOPE.pack(len(packet),MATCH_SYNC,14)+body)
        wrong=qword(0xd4c0767a,43)+bytes(16)
        with self.assertRaises(ValueError):session(ENVELOPE.pack(16+len(wrong),MATCH_SYNC,13)+wrong)
        wrong=qword(0xd4c0767a,42)+qword(0x3a60fe52,102)+bytes(16)
        with self.assertRaises(ValueError):session(ENVELOPE.pack(16+len(wrong),MATCH_SYNC,13)+wrong)

    def setUp(self):
        self.body=qword(0xd4c0767a,42)+qword(0x3a60fe52,101)+bytes(16)
        self.message=ENVELOPE.pack(16+len(self.body),MATCH_SYNC,13)+self.body
        self.options=dict(match_id=42,user_id=101,response_body=result_records()+bytes(16))

    def test_validated_match_result_envelope(self):
        reply=match_sync_reply(self.message,**self.options)
        self.assertEqual(ENVELOPE.unpack_from(reply),(len(reply),MATCH_SYNC,0))
        self.assertEqual(reply[16:],self.options['response_body'])

    def test_wrong_identity_duplicate_fields_truncation_and_type_rejected(self):
        for key,value in (('match_id',43),('user_id',102),('user_id',True)):
            with self.assertRaises(ValueError):match_sync_reply(self.message,**(self.options|{key:value}))
        for body in (self.body[:16]+bytes(16),self.body[:-16]+qword(0xd4c0767a,42)+bytes(16)):
            packet=ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body
            with self.assertRaises(ValueError):match_sync_reply(packet,**self.options)

    def test_opaque_header_context_is_not_login_identity(self):
        packet=ENVELOPE.pack(len(self.message),MATCH_SYNC,0xfedcba9876543210)+self.body
        self.assertIsInstance(match_sync_reply(packet,**self.options),bytes)
        with self.assertRaises(ValueError):match_sync_reply(packet,**(self.options|{'user_id':102}))
        for packet in (self.message[:-1],ENVELOPE.pack(len(self.message),0xc1446436,13)+self.body):
            with self.assertRaises(ValueError):match_sync_reply(packet,**self.options)

    def test_explicit_unassigned_bootstrap_still_requires_trusted_user(self):
        body=qword(0xd4c0767a,0)+qword(0x1780ec1f,0)+qword(0x3a60fe52,101)+bytes(16)
        packet=ENVELOPE.pack(16+len(body),MATCH_SYNC,0)+body
        with self.assertRaises(ValueError):match_sync_reply(packet,**self.options)
        self.assertIsInstance(match_sync_reply(packet,allow_initial=True,**self.options),bytes)
        with self.assertRaises(ValueError):
            match_sync_reply(packet,allow_initial=True,**(self.options|{'user_id':102}))
        with self.assertRaises(ValueError):
            match_sync_reply(ENVELOPE.pack(len(packet),MATCH_SYNC,13)+body,allow_initial=True,**self.options)
