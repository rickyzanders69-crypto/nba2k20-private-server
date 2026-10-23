"""Loopback fixture transport. Does not implement NBA 2K20 authentication/gameplay."""

import argparse
import gzip
import json
import struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tools.scripts.service_fixture import build_demo_fixture, inspect_service_fixture
from tools.scripts.login_fixture import build_demo_login_fixture


class ResearchServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=20218, *, negative_login=False, missing_session_key=False,
                 negative_account_data=False, minimal_account_data=False):
        # Binding is deliberately fixed; there is no option to expose it remotely.
        if sum((negative_login, missing_session_key, negative_account_data, minimal_account_data)) > 1:
            raise ValueError("choose only one protocol probe")
        self.negative_login = negative_login
        self.missing_session_key = missing_session_key
        self.negative_account_data = negative_account_data
        self.minimal_account_data = minimal_account_data
        super().__init__(("127.0.0.1", port), ResearchHandler)


class ResearchHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        # Request URLs and headers may contain private data; don't log them.
        pass

    def respond(self, status, body, content_type, encoding=None, *, fieldlist_size=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if fieldlist_size is not None:
            self.send_header("VCFIELDLIST_SIZE", str(fieldlist_size))
        self.send_header("X-Research-Only", "true")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        if encoding:
            self.send_header("Content-Encoding", encoding)
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def do_GET(self):
        if self.path == "/health":
            report = inspect_service_fixture(build_demo_fixture())
            body = json.dumps({"mode": "synthetic-research",
                               "game_compatible": False,
                               "demo_service_count": report["service_count"]}).encode()
            self.respond(200, body, "application/json")
        elif self.path == "/research/service-fixture":
            body = gzip.compress(build_demo_fixture(), mtime=0)
            self.respond(200, body, "application/octet-stream", "gzip")
        elif self.path == "/research/login-subset-fixture":
            body = gzip.compress(build_demo_login_fixture(), mtime=0)
            self.respond(200, body, "application/octet-stream", "gzip")
        else:
            self.respond(404, b'{"error":"unknown research route"}', "application/json")

    def do_POST(self):
        # The game can append a query string to the configured service URI.
        # Classify only the known path; never log query values.
        account = ((self.server.negative_account_data or self.server.minimal_account_data)
                   and self.path.partition("?")[0] == "/research/account-data")
        if account or ((self.server.negative_login or self.server.missing_session_key)
                       and self.path == "/Session/login"):
            # Bound and discard the body; never interpret or retain credentials.
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1:
                self.respond(400, b'{"error":"unsupported framing"}', "application/json")
                return
            length_text = lengths[0]
            if not length_text.isascii() or not length_text.isdecimal() or len(length_text) > 7:
                self.respond(400, b'{"error":"invalid length"}', "application/json")
                return
            remaining = int(length_text)
            if remaining > 1024 * 1024:
                self.respond(413, b'{"error":"body too large"}', "application/json")
                return
            while remaining:
                consumed = len(self.rfile.read(min(remaining, 8192)))
                if not consumed:
                    self.close_connection = True
                    return
                remaining -= consumed
            # The second probe passes RESULT but intentionally omits SESSION_KEY.
            # It reaches the observed missing-key failure, not session completion.
            result = (0x504521A8 if (self.server.missing_session_key and not account)
                      or (self.server.minimal_account_data and account) else 0x0BADC0DE)
            raw = struct.pack(">IIII", 0xE3920695, 0x1423ADD2, result, 0) + bytes(16)
            body = gzip.compress(raw, mtime=0)
            # Gzip is the binary protocol envelope, not HTTP Content-Encoding.
            self.respond(200, body, "application/octet-stream", fieldlist_size=len(body))
            return
        # Don't consume, retain, or echo game login bodies or credentials.
        self.respond(501, b'{"error":"game protocol not implemented"}', "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=20218)
    probes = parser.add_mutually_exclusive_group()
    probes.add_argument("--negative-login", action="store_true",
                        help="Return a deliberate binary login failure for local research")
    probes.add_argument("--missing-session-key", action="store_true",
                        help="Pass RESULT but deliberately fail the session-key check")
    probes.add_argument("--negative-account-data", action="store_true",
                        help="Return a deliberate failure for the local account-data route")
    probes.add_argument("--minimal-account-data", action="store_true",
                        help="Experimental RESULT-only account success; no profile or career data")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    with ResearchServer(args.port, negative_login=args.negative_login,
                        missing_session_key=args.missing_session_key,
                        negative_account_data=args.negative_account_data,
                        minimal_account_data=args.minimal_account_data) as server:
        print(f"Research fixture server: http://127.0.0.1:{server.server_port}", flush=True)
        print("Synthetic fixtures only; MyCAREER/MyPARK are not implemented.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
