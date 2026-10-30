import socket
import struct
import threading
import unittest
import zlib

from server.world.player_hello_probe import PlayerHelloProbeServer
from server.world.relay_admission import RelayAdmission,encode_connect_request,encode_connect_reply
from server.world.relay_packet import RelayPacket,encode_relay_packet
from server.world.player_archive import PlayerArchive
from tests.test_player_hello import fixture


class PlayerHelloProbeTests(unittest.TestCase):
    def setUp(self):
        self.admission=RelayAdmission(17,23,bytes(range(16)),42)
        # Reuse synthetic player fixture; no private save or player data read.
        fields=[None]*159
        fields[0]=struct.pack('<Q',42)
        fields[94]=zlib.compress(bytes(range(96)))
        self.hello=fixture(PlayerArchive(17,23,tuple(fields)))

    def packet(self,*,channel=17,session_word=23,flags=2):
        return encode_relay_packet(RelayPacket(3,flags,channel,session_word,self.hello))

    def test_extended_window_is_bounded_and_expires_at_configured_deadline(self):
        now=[10.0]
        with PlayerHelloProbeServer(self.admission,user_id=42,machine_id=13,
                                   lifetime_seconds=3600,clock=lambda:now[0]) as server:
            now[0]=910.0
            self.assertFalse(server.metadata()['expired'])
            now[0]=3611.0
            self.assertTrue(server.metadata()['expired'])
        for duration in (0,3601,True):
            with self.assertRaises(ValueError):
                PlayerHelloProbeServer(self.admission,user_id=42,machine_id=13,lifetime_seconds=duration)

    def test_authenticated_socket_path_reaches_seed_without_gameplay_ack(self):
        with PlayerHelloProbeServer(self.admission,user_id=42,machine_id=13) as server:
            thread=threading.Thread(target=server.serve_forever,
                                    kwargs={'poll_interval':.01},daemon=True)
            thread.start()
            try:
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client:
                    client.settimeout(.15)
                    client.sendto(encode_connect_request(self.admission),server.server_address)
                    self.assertEqual(client.recvfrom(128)[0],encode_connect_reply(self.admission))
                    for _ in range(2):
                        client.sendto(self.packet(),server.server_address)
                        with self.assertRaises(socket.timeout):client.recvfrom(4096)
                state=server.metadata()
                self.assertTrue(state['player_snapshot_received'])
                self.assertEqual(state['accepted_snapshots'],1)
                self.assertEqual(state['duplicate_snapshots'],1)
                self.assertFalse(state['implemented_world'])
                self.assertNotIn('PRIVATE',str(state))
            finally:
                server.shutdown();thread.join(timeout=2)
                self.assertFalse(thread.is_alive())
        self.assertFalse(server.metadata()['player_snapshot_received'])

    def test_unauthenticated_peer_header_and_user_cannot_replace_snapshot(self):
        peer=('127.0.0.1',40001);other=('127.0.0.1',40002)
        with PlayerHelloProbeServer(self.admission,user_id=42,machine_id=13) as server:
            server.process_datagram(self.packet(),peer)
            self.assertFalse(server.metadata()['player_snapshot_received'])
            server.process_datagram(encode_connect_request(self.admission),peer)
            for data,source in ((self.packet(),other),(self.packet(channel=18),peer),
                                (self.packet(session_word=24),peer),(self.packet(flags=0),peer),
                                (self.packet()+b'x',peer)):
                server.process_datagram(data,source)
                self.assertFalse(server.metadata()['player_snapshot_received'])
            server.process_datagram(self.packet(),peer)
            self.assertEqual(server.metadata()['accepted_snapshots'],1)
        for user,machine in ((41,13),(42,12)):
            with PlayerHelloProbeServer(self.admission,user_id=user,machine_id=machine) as server:
                server.process_datagram(encode_connect_request(self.admission),peer)
                server.process_datagram(self.packet(),peer)
                self.assertFalse(server.metadata()['player_snapshot_received'])

    def test_expiry_clears_snapshot_and_prevents_readmission(self):
        now=[0]
        with PlayerHelloProbeServer(self.admission,user_id=42,machine_id=13,
                                    lifetime_seconds=1,clock=lambda:now[0]) as server:
            peer=('127.0.0.1',40001)
            server.process_datagram(encode_connect_request(self.admission),peer)
            server.process_datagram(self.packet(),peer)
            self.assertTrue(server.metadata()['player_snapshot_received'])
            now[0]=1;server.service_actions()
            self.assertIsNone(server.process_datagram(encode_connect_request(self.admission),peer))
            self.assertTrue(server.metadata()['expired'])
            self.assertFalse(server.metadata()['admitted'])
            self.assertFalse(server.metadata()['player_snapshot_received'])
