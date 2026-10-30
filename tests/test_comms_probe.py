import io
import base64
import socket
import struct
import threading
import unittest
import time

from server.world.comms_probe import CommsProbeServer, receive_frame, upgrade_response
from server.world.player_archive import PlayerArchive
from tests.test_player_hello import fixture
from server.world.match_sync import MatchSyncSession,MATCH_SYNC
from server.world.hello import ENVELOPE
from tools.scripts.profile_sync_fixture import qword,result_records
from server.world.request_ack import encode_decoded_request_ack
from server.world.object_packet import decode_object_packet,OBJECT_DATA,PLAYER_OBJECT
from server.world.player_archive import decode_player_archive
from server.world.movement import MOVEMENT
from server.world.rec_lobby import RecLobbyService
from tests.test_rec_lobby import entry


def request(path):
    return (f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\n'
            'Connection: keep-alive, Upgrade\r\nSec-WebSocket-Version: 13\r\n'
            'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n').encode()


def masked(payload, opcode=2, final=True):
    mask = b'abcd'
    length = len(payload)
    header = bytes(((128 if final else 0) | opcode, 128 | (length if length < 126 else 126)))
    if length >= 126:
        header += struct.pack('>H', length)
    return header + mask + bytes(v ^ mask[i % 4] for i, v in enumerate(payload))


class CommsTests(unittest.TestCase):
    def test_extended_window_still_rejects_unbounded_lifetimes(self):
        with CommsProbeServer(lifetime_seconds=3600) as server:
            self.assertFalse(server.metadata()['expired'])
        for duration in (0,3601,True):
            with self.assertRaises(ValueError):CommsProbeServer(lifetime_seconds=duration)

    def test_rec_receipt_requires_registered_player_and_releases_on_disconnect(self):
        service=RecLobbyService()
        with CommsProbeServer(user_id=42,machine_id=13,hello_ack_sender=0,rec_lobbies=service) as server:
            self.assertIsNone(server.process_message(entry()))
            self.assertEqual(service.metadata()['reserved_players'],0)
            server.match_sync_handler=MatchSyncSession(match_id=77,user_id=42,machine_id=13,
                response_body=result_records()+bytes(16))
            body=qword(0xd4c0767a,77)+qword(0x3a60fe52,42)+bytes(16)
            server.process_message(ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body)
            fields=[None]*159;fields[0]=struct.pack('<Q',42)
            server.process_message(fixture(PlayerArchive(17,23,tuple(fields))))
            for _ in range(2):
                self.assertEqual(server.process_message(entry()),encode_decoded_request_ack(99,0))
            self.assertEqual(service.metadata()['reserved_players'],1)
            self.assertEqual(server.metadata()['rec_entries'],2)
            server.end_stream()
            self.assertEqual(service.metadata()['reserved_players'],0)
            self.assertFalse(server.metadata()['rec_waiting'])

    def test_new_stream_clears_old_player_and_requires_match_registration_again(self):
        fields=[None]*159;fields[0]=struct.pack('<Q',42)
        old=PlayerArchive(17,23,tuple(fields))
        with CommsProbeServer(user_id=42,machine_id=13,hello_ack_sender=0) as server:
            server.match_sync_handler=MatchSyncSession(match_id=77,user_id=42,machine_id=13,
                response_body=result_records()+bytes(16))
            body=qword(0xd4c0767a,77)+qword(0x3a60fe52,42)+bytes(16)
            registration=ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body
            server.begin_stream();server.process_message(registration)
            self.assertIsNotNone(server.process_message(fixture(old)))
            server.end_stream()
            self.assertFalse(server.metadata()['player_snapshot_received'])
            self.assertFalse(server.match_sync_handler.registered)
            fields[4]=b'\x01\x00\x00\x00'
            refreshed=PlayerArchive(17,23,tuple(fields))
            server.begin_stream()
            server.process_message(registration)
            self.assertIsNotNone(server.process_message(fixture(refreshed)))
            self.assertEqual(server.metadata()['rejected_messages'],0)
            self.assertEqual(server._seed.player,refreshed)

    def test_player_retry_and_newer_revision_do_not_allow_rollback_or_replacement(self):
        fields=[None]*159;fields[0]=struct.pack('<Q',42)
        original=PlayerArchive(17,23,tuple(fields))
        with CommsProbeServer(user_id=42,machine_id=13) as server:
            server.process_message(fixture(original))
            retry=bytearray(fixture(original,metadata=b'changed connection metadata'))
            struct.pack_into('>Q',retry,16,99)
            server.process_message(bytes(retry))
            self.assertEqual(server.metadata()['duplicate_snapshots'],1)
            fields[4]=b'\x01\x00\x00\x00'
            updated=PlayerArchive(17,24,tuple(fields))
            server.process_message(fixture(updated))
            self.assertEqual(server.metadata()['updated_snapshots'],1)
            for invalid in (original,PlayerArchive(18,25,tuple(fields)),
                            PlayerArchive(17,24,original.fields)):
                server.process_message(fixture(invalid))
            self.assertEqual(server.metadata()['rejected_messages'],3)
            self.assertEqual(server._seed.player,updated)

    def test_movement_requires_registered_snapshot_and_expires_with_private_state(self):
        packet=ENVELOPE.pack(30,MOVEMENT,13)+struct.pack('>hhhBIHB',1,2,3,128,4,5,6)
        with CommsProbeServer(user_id=42,machine_id=13) as server:
            server.process_message(packet)
            self.assertFalse(server.metadata()['movement_received'])
            server.match_sync_handler=MatchSyncSession(match_id=77,user_id=42,machine_id=13,
                response_body=result_records()+bytes(16))
            body=qword(0xd4c0767a,77)+qword(0x3a60fe52,42)+bytes(16)
            server.process_message(ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body)
            server.process_message(packet)
            self.assertEqual(server.metadata()['accepted_movements'],0)
            fields=[None]*159;fields[0]=struct.pack('<Q',42)
            server.process_message(fixture(PlayerArchive(17,23,tuple(fields))))
            server.process_message(packet)
            server.process_message(ENVELOPE.pack(30,MOVEMENT,14)+packet[16:])
            self.assertEqual(server.metadata()['accepted_movements'],1)
            self.assertTrue(server.metadata()['movement_received'])
            server.deadline=time.monotonic()-1
            self.assertFalse(server.metadata()['movement_received'])
            self.assertFalse(server.metadata()['player_snapshot_received'])

    def test_established_stream_survives_idle_and_partial_frame_polls(self):
        with CommsProbeServer(lifetime_seconds=10) as server:
            worker=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01})
            worker.start()
            try:
                with socket.create_connection(server.server_address,timeout=5) as client:
                    client.sendall(request(server.path));header=b''
                    while not header.endswith(b'\r\n\r\n'):header+=client.recv(1)
                    frame=masked(b'ping',opcode=9)
                    client.sendall(frame[:1])
                    time.sleep(3.2)
                    client.sendall(frame[1:])
                    self.assertEqual(client.recv(6),b'\x8a\x04ping')
            finally:
                server.shutdown();worker.join(2)
            self.assertFalse(worker.is_alive())

    def test_initial_player_object_preserves_authenticated_snapshot(self):
        fields=[None]*159;fields[0]=struct.pack('<Q',42)
        player=PlayerArchive(17,23,tuple(fields));hello=fixture(player)
        with CommsProbeServer(user_id=42,machine_id=13,hello_ack_sender=0,
                              initial_player_snapshot=True) as server:
            server.match_sync_handler=MatchSyncSession(match_id=77,user_id=42,machine_id=13,
                response_body=result_records()+bytes(16))
            body=qword(0xd4c0767a,77)+qword(0x3a60fe52,42)+bytes(16)
            server.process_message(ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body)
            ack,data=server.process_message(hello)
            self.assertEqual(ack,encode_decoded_request_ack(7,0))
            packet=decode_object_packet(data)
            self.assertEqual((packet.kind,packet.object_type,packet.object_id),(OBJECT_DATA,PLAYER_OBJECT,17))
            self.assertEqual(decode_player_archive(packet.payload),player)
            self.assertEqual(server.metadata()['initial_player_objects'],1)
            self.assertFalse(server.metadata()['implemented_world'])

    def test_optional_hello_receipt_requires_registered_match_and_valid_player(self):
        fields=[None]*159;fields[0]=struct.pack('<Q',42)
        hello=fixture(PlayerArchive(17,23,tuple(fields)))
        with CommsProbeServer(user_id=42,machine_id=13,hello_ack_sender=0) as server:
            server.match_sync_handler=MatchSyncSession(match_id=77,user_id=42,machine_id=13,
                response_body=result_records()+bytes(16))
            self.assertIsNone(server.process_message(hello))
            body=qword(0xd4c0767a,77)+qword(0x3a60fe52,42)+bytes(16)
            server.process_message(ENVELOPE.pack(16+len(body),MATCH_SYNC,13)+body)
            self.assertEqual(server.process_message(hello),encode_decoded_request_ack(7,0))
            fields[0]=struct.pack('<Q',43)
            self.assertIsNone(server.process_message(fixture(PlayerArchive(17,23,tuple(fields)))))
            self.assertEqual(server.metadata()['hello_receipts'],1)

    def test_authenticated_seed_duplicate_wrong_identity_and_close_cleanup(self):
        fields=[None]*159
        fields[0]=struct.pack('<Q',42)
        hello=fixture(PlayerArchive(17,23,tuple(fields)))
        with CommsProbeServer(user_id=42,machine_id=13) as server:
            server.process_message(hello)
            server.process_message(hello)
            state=server.metadata()
            self.assertTrue(state['player_snapshot_received'])
            self.assertEqual((state['accepted_snapshots'],state['duplicate_snapshots']),(1,1))
            self.assertEqual(state['envelope_kind'],'0xc1446436')
        self.assertFalse(server.metadata()['player_snapshot_received'])
        for user,machine in ((41,13),(42,12)):
            with CommsProbeServer(user_id=user,machine_id=machine) as server:
                server.process_message(hello)
                self.assertFalse(server.metadata()['player_snapshot_received'])
                self.assertEqual(server.metadata()['rejected_messages'],1)

    def test_application_diagnostics_are_bounded_and_exclude_payload(self):
        with CommsProbeServer(user_id=42,machine_id=13) as server:
            for _ in range(12):server.process_message(b'private-player-data')
            events=server.metadata()['application_events']
            self.assertEqual(len(events),8)
            self.assertEqual(events[-1]['failure'],'hello-size')
            self.assertNotIn('private-player-data',repr(events))

    def test_pinned_native_nonce_compatibility_is_explicit_and_bounded(self):
        key=base64.urlsafe_b64encode(bytes(range(23))).rstrip(b'=')
        raw=request('/x').replace(b'dGhlIHNhbXBsZSBub25jZQ==',key)
        with self.assertRaises(ValueError):upgrade_response(raw,'/x')
        self.assertTrue(upgrade_response(raw,'/x',native_key=True).startswith(b'HTTP/1.1 101'))
        with self.assertRaises(ValueError):
            upgrade_response(raw.replace(key,base64.urlsafe_b64encode(bytes(255))),'/x',native_key=True)
        with self.assertRaises(ValueError):
            upgrade_response(raw.replace(key,b'!'*31),'/x',native_key=True)

    def test_rfc_handshake_and_endpoint_rejection(self):
        self.assertIn(b's3pPLMBiTxaQ9kYGzzhZRbK+xOo=', upgrade_response(request('/x'), '/x'))
        for raw in (request('/wrong'), request('/x').replace(b'13\r\n', b'12\r\n'),
                    request('/x').replace(b'Connection:', b'Upgrade:')):
            with self.assertRaises(ValueError):
                upgrade_response(raw, '/x')

    def test_masked_short_extended_and_fragment_frames(self):
        for count in (0, 125, 126, 32768):
            payload = b'x' * count
            self.assertEqual(receive_frame(io.BytesIO(masked(payload)).read), (True, 2, payload))
        self.assertEqual(receive_frame(io.BytesIO(masked(b'a', final=False)).read), (False, 2, b'a'))
        for raw in (b'\x82\x00', b'\xc2\x80', b'\x89\xfe\x00\x7e',
                    b'\x82\xff' + struct.pack('>Q', 65536), b'\x82\xfe\x00\x01'):
            with self.assertRaises(ValueError):
                receive_frame(io.BytesIO(raw).read)

    def test_actual_stream_upgrade_ping_and_binary_without_application_ack(self):
        with CommsProbeServer() as server:
            worker = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .01})
            worker.start()
            try:
                self.assertTrue(server.endpoint().startswith('ws://127.0.0.1:'))
                with socket.create_connection(server.server_address, timeout=1) as client:
                    client.sendall(request(server.path))
                    header = b''
                    while not header.endswith(b'\r\n\r\n'):
                        header += client.recv(1)
                    self.assertTrue(header.startswith(b'HTTP/1.1 101'))
                    client.sendall(masked(b'private-profile') + masked(b'ping', opcode=9))
                    self.assertEqual(client.recv(6), b'\x8a\x04ping')
                    client.sendall(masked(b'', opcode=8))
                    self.assertEqual(client.recv(2), b'\x88\x00')
                metadata = server.metadata()
                self.assertEqual((metadata['upgrades'], metadata['messages'], metadata['payload_bytes']), (1, 1, 15))
                self.assertFalse(metadata['implemented_world'])
                self.assertNotIn('private-profile', repr(metadata))
            finally:
                server.shutdown()
                worker.join(2)
        with self.assertRaises(ValueError):
            server.endpoint()
