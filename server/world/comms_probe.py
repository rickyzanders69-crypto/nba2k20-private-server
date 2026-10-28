"""Bounded loopback WebSocket transport diagnostic; no world/gameplay ACKs.

The observed Comms client uses an HTTP upgrade then RFC 6455 framing.
Only frame metadata is retained. Application messages are not yet interpreted.
"""
import base64
import hashlib
import secrets
import socketserver
import struct
import time

MAX_MESSAGE = 32768


def upgrade_response(request, path, *, native_key=False):
    if len(request) > 8192 or not request.endswith(b'\r\n\r\n'):
        raise ValueError('invalid upgrade size or terminator')
    lines = request.decode('ascii').split('\r\n')
    if lines[0] != f'GET {path} HTTP/1.1':
        raise ValueError('unexpected local endpoint')
    headers = {}
    for line in lines[1:-2]:
        name, value = line.split(':', 1)
        name = name.strip().lower()
        if name in headers:
            raise ValueError('duplicate upgrade header')
        headers[name] = value.strip()
    if (headers.get('upgrade', '').lower() != 'websocket'
            or 'upgrade' not in [v.strip().lower() for v in headers.get('connection', '').split(',')]
            or headers.get('sec-websocket-version') != '13'):
        raise ValueError('unsupported upgrade')
    key = headers.get('sec-websocket-key', '')
    # The pinned PC client base64url-encodes 256 random bytes at 1FDFAE0,
    # unlike RFC 6455's standard 16-byte nonce. Limit this compatibility
    # exception to that exact size and alphabet; hash the original key text.
    decoded = base64.b64decode(key, altchars=b'-_' if native_key else None, validate=True)
    if len(decoded) != 16 and not (native_key and len(decoded) == 256):
        raise ValueError('invalid websocket key')
    accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest())
    return (b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n'
            b'Connection: Upgrade\r\nSec-WebSocket-Accept: ' + accept + b'\r\n\r\n')


def receive_frame(read_exact):
    first, second = read_exact(2)
    opcode = first & 15
    if first & 0x70 or not second & 0x80 or opcode not in (0, 1, 2, 8, 9, 10):
        raise ValueError('unsupported or unmasked client frame')
    length = second & 127
    if length == 126:
        length = struct.unpack('>H', read_exact(2))[0]
        if length < 126:
            raise ValueError('noncanonical frame length')
    elif length == 127:
        length = struct.unpack('>Q', read_exact(8))[0]
        if length < 65536:
            raise ValueError('noncanonical frame length')
    if length > MAX_MESSAGE or opcode >= 8 and (length > 125 or not first & 0x80):
        raise ValueError('frame exceeds diagnostic limit')
    mask = read_exact(4)
    payload = read_exact(length)
    return bool(first & 0x80), opcode, bytes(v ^ mask[i % 4] for i, v in enumerate(payload))


class _Handler(socketserver.BaseRequestHandler):
    def handle(self):
        server = self.server
        if time.monotonic() >= server.deadline:
            return
        self.request.settimeout(min(3, max(.01, server.deadline-time.monotonic())))
        def exact(count):
            result = bytearray()
            while len(result) < count:
                part = self.request.recv(count-len(result))
                if not part:
                    raise EOFError()
                result.extend(part)
            return bytes(result)
        try:
            header = bytearray()
            while not header.endswith(b'\r\n\r\n'):
                if len(header) >= 8192:
                    raise ValueError('upgrade too large')
                header.extend(exact(1))
            self.request.sendall(upgrade_response(bytes(header), server.path, native_key=True))
            server.upgrades += 1
            fragmented = False
            total = 0
            while time.monotonic() < server.deadline:
                final, opcode, payload = receive_frame(exact)
                if opcode == 8:
                    self.request.sendall(b'\x88\x00')
                    return
                if opcode == 9:
                    self.request.sendall(bytes((0x8a, len(payload))) + payload)
                    continue
                if opcode == 10:
                    continue
                if (opcode == 0) != fragmented:
                    raise ValueError('invalid fragment sequence')
                total += len(payload)
                if total > MAX_MESSAGE:
                    raise ValueError('message exceeds diagnostic limit')
                fragmented = not final
                server.frames += 1
                server.payload_bytes += len(payload)
                if final:
                    server.messages += 1
                    total = 0
                # Deliberately no application ACK or fabricated world data.
        except (ValueError, UnicodeError, EOFError, OSError) as error:
            server.closed_connections += 1
            server.last_error = type(error).__name__


class CommsProbeServer(socketserver.TCPServer):
    """One bounded local stream at a time, with an unguessable discovery path."""
    def __init__(self, *, lifetime_seconds=60):
        if type(lifetime_seconds) is not int or not 1 <= lifetime_seconds <= 900:
            raise ValueError('bounded lifetime required')
        self.deadline = time.monotonic() + lifetime_seconds
        self.path = '/comms/' + secrets.token_hex(24)
        self.upgrades = self.frames = self.messages = self.payload_bytes = self.closed_connections = 0
        self.last_error = None
        super().__init__(('127.0.0.1', 0), _Handler)

    def endpoint(self):
        if self.fileno() < 0 or time.monotonic() >= self.deadline:
            raise ValueError('local stream listener unavailable')
        return f'ws://127.0.0.1:{self.server_address[1]}{self.path}'

    def metadata(self):
        return dict(implemented_world=False, expired=time.monotonic() >= self.deadline,
                    upgrades=self.upgrades, frames=self.frames, messages=self.messages,
                    payload_bytes=self.payload_bytes, closed_connections=self.closed_connections,
                    last_error=self.last_error)
