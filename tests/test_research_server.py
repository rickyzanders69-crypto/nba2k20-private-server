import http.client
import gzip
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

    def test_opt_in_negative_login_has_game_observed_envelope_and_bounds(self):
        with ResearchServer(0, negative_login=True) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                cases = [({"Content-Length": "13"}, b"PRIVATE-TOKEN", 200),
                         ({"Content-Length": "1048577"}, None, 413),
                         ({"Content-Length": "-1"}, None, 400),
                         ({"Transfer-Encoding": "chunked"}, None, 400)]
                for headers, request_body, expected_status in cases:
                    with self.subTest(headers=headers):
                        connection = http.client.HTTPConnection("127.0.0.1", server.server_port,
                                                               timeout=5)
                        try:
                            connection.request("POST", "/Session/login", request_body, headers)
                            response = connection.getresponse()
                            body = response.read()
                            self.assertEqual(response.status, expected_status)
                            self.assertNotIn(b"PRIVATE-TOKEN", body)
                            if expected_status == 200:
                                self.assertEqual(int(response.getheader("VCFIELDLIST_SIZE")), len(body))
                                self.assertEqual(int(response.getheader("Content-Length")), len(body))
                                self.assertIsNone(response.getheader("Content-Encoding"))
                                self.assertEqual(gzip.decompress(body), bytes.fromhex(
                                    "e39206951423add20badc0de00000000") + bytes(16))
                        finally:
                            connection.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_missing_key_probe_passes_result_but_cannot_supply_session_key(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, negative_login=True, missing_session_key=True)
        with ResearchServer(0, missing_session_key=True) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                connection.request("POST", "/Session/login", b"")
                response = connection.getresponse()
                body = response.read()
                self.assertEqual(response.status, 200)
                self.assertEqual(int(response.getheader("VCFIELDLIST_SIZE")), len(body))
                # Exact table membership: RESULT only, followed by the terminator.
                self.assertEqual(gzip.decompress(body), bytes.fromhex(
                    "e39206951423add2504521a800000000") + bytes(16))
            finally:
                connection.close()
                server.shutdown()
                thread.join(timeout=5)

    def test_account_failure_probe_handles_query_without_reflecting_values(self):
        with ResearchServer(0, negative_account_data=True) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for route, status in (("/research/account-data", 200),
                                      ("/research/account-data?x=PRIVATE-TOKEN", 200),
                                      ("/research/account-data/other", 501),
                                      ("/Session/login", 501)):
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        connection.request("POST", route, b"PRIVATE-TOKEN")
                        response = connection.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, status)
                        self.assertNotIn(b"PRIVATE-TOKEN", body)
                        if status == 200:
                            self.assertEqual(int(response.getheader("VCFIELDLIST_SIZE")), len(body))
                            self.assertIsNone(response.getheader("Content-Encoding"))
                            self.assertEqual(gzip.decompress(body), bytes.fromhex(
                                "e39206951423add20badc0de00000000") + bytes(16))
                    finally:
                        connection.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_minimal_account_probe_has_only_success_result_and_refuses_login(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, minimal_account_data=True, negative_account_data=True)
        with ResearchServer(0, minimal_account_data=True) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for route, status in (("/research/account-data?x=PRIVATE-TOKEN", 200),
                                      ("/Session/login", 501)):
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        connection.request("POST", route, b"PRIVATE-TOKEN")
                        response = connection.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, status)
                        self.assertNotIn(b"PRIVATE-TOKEN", body)
                        if status == 200:
                            self.assertEqual(int(response.getheader("VCFIELDLIST_SIZE")), len(body))
                            self.assertIsNone(response.getheader("Content-Encoding"))
                            self.assertEqual(gzip.decompress(body), bytes.fromhex(
                                "e39206951423add2504521a800000000") + bytes(16))
                    finally:
                        connection.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
