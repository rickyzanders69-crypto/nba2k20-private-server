import io
import base64
import socket
import struct
import threading
import unittest

from server.world.comms_probe import CommsProbeServer, receive_frame, upgrade_response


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
    def test_pinned_native_nonce_compatibility_is_explicit_and_bounded(self):
        key=base64.urlsafe_b64encode(bytes(range(256)))
        raw=request('/x').replace(b'dGhlIHNhbXBsZSBub25jZQ==',key)
        with self.assertRaises(ValueError):upgrade_response(raw,'/x')
        self.assertTrue(upgrade_response(raw,'/x',native_key=True).startswith(b'HTTP/1.1 101'))
        with self.assertRaises(ValueError):
            upgrade_response(raw.replace(key,base64.urlsafe_b64encode(bytes(255))),'/x',native_key=True)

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
