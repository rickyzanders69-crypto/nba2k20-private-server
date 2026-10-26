import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest

from server.research_server import ResearchServer


class VCProbeTests(unittest.TestCase):
    def test_native_balance_and_negative_earn_never_credit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            server = ResearchServer(0, profile_store=root / 'profile',
                                    reward_ledger=root / 'vc.sqlite3', vc_probe=True,
                                    upgrade_price_probe=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def request(method, path, body=None, headers=None):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    connection.request(method, path, body=body, headers=headers or {})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()
            try:
                server.reward_ledger.credit_completed_game(account='local-research-player',
                    career='test', season='rookie', scheduled_game='001',
                    competition='nba_regular', completion_verified=True)
                status, body = request('POST', '/research/vc-balance', b'')
                self.assertEqual(status, 200)
                decoded = gzip.decompress(body)
                self.assertEqual(struct.unpack_from('>I', decoded, 8)[0], 0x504521A8)
                self.assertEqual(struct.unpack_from('>Q', decoded, 24)[0], 100000)
                earn = struct.pack('>IIII', 0x11111111, 0x1423ADD2, 99999, 0) + bytes(16)
                status, body = request('POST', '/research/vc-earn-probe?private=secret', earn)
                self.assertEqual(status, 200)
                self.assertEqual(struct.unpack_from('>I', gzip.decompress(body), 8)[0], 0x0BADC0DE)
                _, health = request('GET', '/health')
                report = json.loads(health)
                self.assertEqual(report['career_rewards']['last_earn_shape']['record_count'], 1)
                self.assertNotIn(b'secret', health)
                self.assertNotIn(b'99999', health)
                request('POST', '/research/vc-earn-probe', b'broken')
                self.assertEqual(server.vc_request_shape, {'parsed': False})
                self.assertEqual(server.reward_ledger.balance('local-research-player'), 100000)
                status, body = request('POST', '/research/upgrade-price-probe', earn)
                self.assertEqual(status, 200)
                self.assertEqual(struct.unpack_from('>I', gzip.decompress(body), 8)[0], 0x0BADC0DE)
                self.assertEqual(server.upgrade_price_shape['record_count'], 1)
                self.assertEqual(server.reward_ledger.balance('local-research-player'), 100000)
                status, _ = request('POST', '/research/upgrade-price-probe', b'', {'Content-Length':'65537'})
                self.assertEqual(status, 413)
                _, login = request('POST', '/Session/login', b'')
                for service in (0x8623772D, 0x8C262990, 0x5008DCB8, 0x5978B00C, 0x6DCBB27D):
                    self.assertIn(struct.pack('>I', service), gzip.decompress(login))
                # Explicit price probe can refresh the missing service without
                # changing normal minimal renewal responses.
                fixture = server.profile_fixture
                fixture.routes = fixture.routes | {'/Session/update'}
                _, renewal = fixture.response('/Session/update', server.server_port)
                self.assertIn(struct.pack('>I', 0x6DCBB27D), gzip.decompress(renewal))
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_probe_requires_explicit_ledger(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, vc_probe=True)
        with self.assertRaises(ValueError):
            ResearchServer(0, upgrade_price_probe=True)
