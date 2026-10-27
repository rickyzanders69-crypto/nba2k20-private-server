import socket
import threading
import unittest

from server.world.relay_admission import RelayAdmission, encode_connect_request, encode_connect_reply
from server.world.relay_listener import RelayAdmissionServer


class RelayListenerTests(unittest.TestCase):
    def test_loopback_exchange_retries_and_rejection(self):
        admission = RelayAdmission(17, 23, bytes(range(16)), 42)
        with RelayAdmissionServer(admission) as server:
            worker = threading.Thread(target=server.serve_forever,
                                      kwargs={'poll_interval': .01}, daemon=True)
            worker.start()
            try:
                self.assertEqual(server.server_address[0], '127.0.0.1')
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
                    client.settimeout(.15)
                    request = encode_connect_request(admission)
                    # Oversized and wrong-token packets must not admit or cause
                    # an amplification response. Next valid retry still works.
                    bad = bytearray(request); bad[8] ^= 1
                    for packet in (request + bytes(2048), bytes(bad)):
                        client.sendto(packet, server.server_address)
                        with self.assertRaises(socket.timeout):
                            client.recvfrom(128)
                    for _ in range(2):
                        client.sendto(request, server.server_address)
                        reply, source = client.recvfrom(128)
                        self.assertEqual(source, server.server_address)
                        self.assertEqual(reply, encode_connect_reply(admission))
            finally:
                server.shutdown()
                worker.join(timeout=2)
                self.assertFalse(worker.is_alive())
