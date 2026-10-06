"""Loopback fixture transport. Does not implement NBA 2K20 authentication/gameplay."""

import argparse
import gzip
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tools.scripts.service_fixture import build_demo_fixture, inspect_service_fixture
from tools.scripts.login_fixture import build_demo_login_fixture


class ResearchServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=20218):
        # Binding is deliberately fixed; there is no option to expose it remotely.
        super().__init__(("127.0.0.1", port), ResearchHandler)


class ResearchHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        # Request URLs and headers may contain private data; don't log them.
        pass

    def respond(self, status, body, content_type, encoding=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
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
        # Don't consume, retain, or echo game login bodies or credentials.
        self.respond(501, b'{"error":"game protocol not implemented"}', "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=20218)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    with ResearchServer(args.port) as server:
        print(f"Research fixture server: http://127.0.0.1:{server.server_port}", flush=True)
        print("Synthetic fixtures only; MyCAREER/MyPARK are not implemented.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
