import dataclasses
import gzip
import socket
import threading
import struct
import unittest
from server.world.discovery_probe import LocalDiscoveryProbe
from server.world.relay_admission import RelayAdmission, encode_connect_request, encode_connect_reply
from server.world.player_hello_probe import PlayerHelloProbeServer
from server.world.relay_endpoint import LocalRelayEndpoint
from server.world.comms_probe import CommsProbeServer
from tools.scripts.response_fixture import inspect_response_fixture


class DiscoveryProbeTests(unittest.TestCase):
    def setUp(self):
        self.probe=LocalDiscoveryProbe(LocalRelayEndpoint(32123,17),
                                      RelayAdmission(17,23,bytes(range(16)),42),101,13)

    def test_endpoint_native_byte_order_and_credential_reference(self):
        raw=gzip.decompress(self.probe.response())
        report=inspect_response_fixture(raw)
        fields={r['field_id']:r for r in report['records']}
        for field in ('6cd5d4f9','d404be52'):
            r=fields[field];self.assertEqual(r['kind'],'network-address')
            self.assertEqual(struct.unpack_from('>IHH',raw,r['offset']+8),(0x7f000001,32123,17))
        self.assertEqual(struct.unpack_from('>I',raw,fields['2a6acaad']['offset']+8)[0],0xecbccdf8)
        r=fields['ae6eea84'];at=r['payload_offset']
        self.assertEqual(raw[at:at+r['payload_bytes']],self.probe.admission.token)
        for field,value in [('d4c0767a',42),('c56500f9',13),('92cd7d5b',13),('3a60fe52',101),('8c9ef2cf',1),('a2026379',23)]:
            self.assertEqual(struct.unpack_from('>Q',raw,fields[field]['offset']+8)[0],value)
        self.assertNotIn('101',repr(self.probe))

    def test_invalid_local_configuration_rejected(self):
        for port,channel in [(0,17),(-1,17),(65536,17),(True,17),(32123,65536)]:
            with self.assertRaises(ValueError):LocalRelayEndpoint(port,channel)
        for changes in ({'user_id':0},{'machine_id':True},{'endpoint':LocalRelayEndpoint(32123,18)},
                        {'admission':RelayAdmission(17,0,bytes(16),42)},
                        {'admission':RelayAdmission(17,23,bytes(16),0)}):
            with self.assertRaises(ValueError):dataclasses.replace(self.probe,**changes)

    def test_comms_string_requires_live_listener_and_preserves_token_offset(self):
        with CommsProbeServer() as comms:
            probe=dataclasses.replace(self.probe,comms=comms)
            raw=gzip.decompress(probe.response())
            fields={r['field_id']:r for r in inspect_response_fixture(raw)['records']}
            string=fields['62d10724']
            self.assertEqual(string['kind'],'narrow-string')
            at=string['payload_offset']
            self.assertEqual(raw[at:at+string['payload_bytes']],comms.endpoint().encode()+b'\0')
            token=fields['ae6eea84'];at=token['payload_offset']
            self.assertEqual(raw[at:at+16],self.probe.admission.token)
        with self.assertRaises(ValueError):probe.response()

    def test_discovered_endpoint_reaches_real_bound_listener(self):
        admission=self.probe.admission
        with PlayerHelloProbeServer(admission,user_id=101,machine_id=13) as server:
            worker=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
            worker.start()
            try:
                probe=dataclasses.replace(self.probe,endpoint=LocalRelayEndpoint(server.server_address[1],17))
                raw=gzip.decompress(probe.response())
                fields={r['field_id']:r for r in inspect_response_fixture(raw)['records']}
                def number(field):return struct.unpack_from('>Q',raw,fields[field]['offset']+8)[0]
                at=fields['ae6eea84']['payload_offset'];token=raw[at:at+16]
                ip,port,channel=struct.unpack_from('>IHH',raw,fields['6cd5d4f9']['offset']+8)
                discovered=RelayAdmission(channel,number('a2026379'),token,number('d4c0767a'))
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client:
                    client.settimeout(1)
                    client.sendto(encode_connect_request(discovered),(socket.inet_ntoa(struct.pack('>I',ip)),port))
                    reply,_=client.recvfrom(128)
                    self.assertEqual(reply,encode_connect_reply(discovered))
                    self.assertTrue(server.metadata()['admitted'])
                    self.assertFalse(server.metadata()['implemented_world'])
            finally:server.shutdown();worker.join(2)
