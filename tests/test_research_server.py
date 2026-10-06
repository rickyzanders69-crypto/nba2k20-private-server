import http.client
import json
import threading
import unittest

from server.research_server import ResearchServer
from tools.scripts.service_fixture import build_demo_fixture, inspect_service_fixture
from tools.scripts.login_fixture import inspect_login_subset_fixture


class ResearchServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ResearchServer(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port,
                                               timeout=5)
        try:
            connection.request(method, path, body=body)
            response = connection.getresponse()
            data = response.read()
            return response.status, dict(response.getheaders()), data
        finally:
            connection.close()

    def test_loopback_health_is_explicit_about_compatibility(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, headers, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"mode": "synthetic-research",
                                          "game_compatible": False,
                                          "demo_service_count": 2})
        self.assertEqual(headers["X-Research-Only"], "true")

    def test_binary_fixture_crosses_real_http_with_correct_framing(self):
        status, headers, body = self.request("GET", "/research/service-fixture")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Encoding"], "gzip")
        self.assertEqual(int(headers["Content-Length"]), len(body))
        raw = build_demo_fixture()
        self.assertEqual(raw[:16], bytes.fromhex("c493acfe1423add20000000100000000"))
        expected = inspect_service_fixture(raw)
        self.assertEqual(inspect_service_fixture(body), {**expected, "wrapper": "gzip"})

    def test_game_routes_never_report_login_success_or_echo_body(self):
        status, _, body = self.request("POST", "/Session/login", b"PRIVATE-TOKEN")
        self.assertEqual(status, 501)
        self.assertNotIn(b"PRIVATE-TOKEN", body)
        self.assertEqual(self.request("GET", "/missing")[0], 404)

    def test_nested_login_subset_crosses_http_without_claiming_game_acceptance(self):
        status, headers, body = self.request("GET", "/research/login-subset-fixture")
        self.assertEqual(status, 200)
        self.assertEqual(int(headers["Content-Length"]), len(body))
        report = inspect_login_subset_fixture(body)
        self.assertFalse(report["game_compatible"])
        self.assertEqual(report["services"]["service_count"], 2)


if __name__ == "__main__":
    unittest.main()
