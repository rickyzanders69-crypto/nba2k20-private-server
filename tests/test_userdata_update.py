import struct
import unittest
import zlib
from server.world.userdata_update import userdata_loopback,USERDATA_PACKET,USERDATA,RAW_BYTES
from server.world.comms_probe import CommsProbeServer


def packet(raw=None, *, sender=7,context=0,subtype=USERDATA,compressed=None):
    blob=compressed if compressed is not None else zlib.compress(raw if raw is not None else bytes(RAW_BYTES))
    body=struct.pack('>IIII',0x970E50DF,0x36182E83,0,len(blob))
    body+=struct.pack('>IIII',0xB18F14CE,0x1423ADD2,subtype,0)+bytes(16)+blob
    return struct.pack('<IIQ',28+len(body),USERDATA_PACKET,sender)+struct.pack('>QI',context,len(body))+body


class UserdataUpdateTests(unittest.TestCase):
    def test_same_client_payload_preserved_with_server_sender(self):
        request=packet()
        response=userdata_loopback(request,machine_id=7,server_machine_id=9)
        self.assertEqual(response[16:],request[16:])
        self.assertEqual(struct.unpack_from('<Q',response,8)[0],9)

    def test_rejects_foreign_context_subtype_and_inflation(self):
        for request in (packet(sender=8),packet(context=1),packet(subtype=1),packet(raw=bytes(RAW_BYTES+1)),
                        packet(raw=bytes(RAW_BYTES-1)),packet(compressed=b'invalid'),
                        packet(compressed=zlib.compress(bytes(RAW_BYTES))+b'extra'),packet()[:-1]):
            with self.assertRaises(ValueError):userdata_loopback(request,machine_id=7,server_machine_id=9)

    def test_probe_off_by_default_and_requires_registration(self):
        server=CommsProbeServer(user_id=42,machine_id=7,hello_ack_sender=9,userdata_apply_probe=True)
        try:
            self.assertIsNone(server.process_message(packet()))
            self.assertEqual(server.userdata_replies,0)
            self.assertEqual(server.application_events[-1]['failure'],'userdata-validation')
        finally:server.server_close()
        server=CommsProbeServer(user_id=42,machine_id=7,hello_ack_sender=9)
        try:
            self.assertFalse(server.userdata_apply_probe)
            self.assertIsNone(server.process_message(packet()))
        finally:server.server_close()
