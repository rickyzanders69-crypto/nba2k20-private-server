"""Bounded loopback WebSocket transport diagnostic; no world/gameplay ACKs.

The observed Comms client uses an HTTP upgrade then RFC 6455 framing.
Match synchronization and authenticated player HELLO receipt are supported.
World initialization and gameplay remain unimplemented.
"""
import base64
import hashlib
import secrets
import socketserver
import struct
import time
from server.world.player_hello import decode_player_hello_seed
from server.world.relay_admission import _unsigned
from server.world.match_sync import MATCH_SYNC,MatchSyncSession
from server.world.request_ack import encode_decoded_request_ack
from server.world.object_packet import WorldObjectPacket,OBJECT_DATA,PLAYER_OBJECT,encode_object_packet
from server.world.player_archive import encode_player_archive
from server.world.movement import MOVEMENT,decode_movement
from server.world.rec_lobby import COMMAND_PACKET,RecLobbyService,decode_rec_entry
from server.world.userdata_update import USERDATA_PACKET,userdata_loopback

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
    # Actual pinned-client requests contain a 31-character unpadded key.
    # Do not infer encoded output size from the native encoder's input bound.
    # This explicit local compatibility path still hashes the original text.
    native_nonce = (native_key and len(key) == 31
                    and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_/+' for c in key))
    if not native_nonce and len(base64.b64decode(key, validate=True)) != 16:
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
        upgraded=False
        def exact(count):
            result = bytearray()
            while len(result) < count:
                if server.stopping or time.monotonic()>=server.deadline:raise EOFError()
                try:part = self.request.recv(count-len(result))
                except TimeoutError:
                    if not upgraded:raise
                    # A quiet established world stream is not a disconnect.
                    # Preserve partially received frame bytes across polls.
                    continue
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
            for line in bytes(header).split(b'\r\n'):
                if line.lower().startswith(b'sec-websocket-key:'):
                    key=line.split(b':',1)[1].strip()
                    server.last_key_characters=len(key)
                    server.last_key_padding=len(key)-len(key.rstrip(b'='))
            self.request.sendall(upgrade_response(bytes(header), server.path, native_key=True))
            upgraded=True
            server.begin_stream()
            self.request.settimeout(.25)
            server.upgrades += 1
            fragmented = False
            total = 0
            message = bytearray()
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
                message.extend(payload)
                server.frames += 1
                server.payload_bytes += len(payload)
                if final:
                    server.messages += 1
                    reply=server.process_message(bytes(message))
                    replies=reply if isinstance(reply,tuple) else (() if reply is None else (reply,))
                    if len(replies)>2:raise ValueError('too many diagnostic replies')
                    for reply in replies:
                        length=len(reply)
                        if length>MAX_MESSAGE:raise ValueError('reply too large')
                        header=bytes((0x82,length)) if length<126 else b'\x82\x7e'+struct.pack('>H',length)
                        self.request.sendall(header+reply)
                    message.clear()
                    total = 0
                # Only explicitly validated receipts; no fabricated world data.
        except (ValueError, UnicodeError, EOFError, OSError) as error:
            server.closed_connections += 1
            server.last_error = type(error).__name__
        finally:
            if upgraded:server.end_stream()


class CommsProbeServer(socketserver.TCPServer):
    """One bounded local stream at a time, with an unguessable discovery path."""
    def __init__(self, *, lifetime_seconds=60, user_id=None, machine_id=None,
                 hello_ack_sender=None, initial_player_snapshot=False,rec_lobbies=None,userdata_apply_probe=False):
        if type(lifetime_seconds) is not int or not 1 <= lifetime_seconds <= 3600:
            raise ValueError('bounded lifetime required')
        self.deadline = time.monotonic() + lifetime_seconds
        self.stopping=False
        if (user_id is None) != (machine_id is None):
            raise ValueError('both authenticated identities required')
        for identity in (user_id,machine_id):
            if identity is not None:
                _unsigned(identity,64)
                if not identity:raise ValueError('nonzero authenticated identity required')
        self.user_id,self.machine_id=user_id,machine_id
        if hello_ack_sender is not None:_unsigned(hello_ack_sender,64)
        self.hello_ack_sender=hello_ack_sender
        if type(userdata_apply_probe) is not bool or (userdata_apply_probe and (user_id is None or hello_ack_sender is None)):
            raise ValueError('authenticated userdata probe identity required')
        self.userdata_apply_probe=userdata_apply_probe
        self.userdata_replies=0
        if rec_lobbies is not None and not isinstance(rec_lobbies,RecLobbyService):
            raise ValueError('trusted Rec lobby service required')
        if rec_lobbies is not None and (user_id is None or hello_ack_sender is None):
            raise ValueError('authenticated Rec receipt identity required')
        self.rec_lobbies=rec_lobbies
        self._rec_ticket=None
        self._rec_owner=object()
        self.rec_entries=self.rec_receipts=0
        if type(initial_player_snapshot) is not bool:raise ValueError('explicit snapshot option required')
        if initial_player_snapshot and hello_ack_sender is None:raise ValueError('snapshot requires receipt identity')
        self.initial_player_snapshot=initial_player_snapshot
        self.initial_player_objects=0
        self.hello_receipts=0
        self._seed=self._digest=None
        self._movement=None
        self.accepted_movements=0
        self.unsupported_messages=0
        self.accepted_snapshots=self.duplicate_snapshots=self.rejected_messages=0
        self.updated_snapshots=0
        self.envelope_kind=None
        self.match_sync_handler=None
        self.match_sync_replies=0
        self.match_sync_error=None
        self.match_sync_shape=None
        self.application_events=[]
        self.path = '/comms/' + secrets.token_hex(24)
        self.upgrades = self.frames = self.messages = self.payload_bytes = self.closed_connections = 0
        self.last_error = None
        self.last_key_characters = self.last_key_padding = None
        super().__init__(('127.0.0.1', 0), _Handler)

    def endpoint(self):
        if self.fileno() < 0 or time.monotonic() >= self.deadline:
            raise ValueError('local stream listener unavailable')
        return f'ws://127.0.0.1:{self.server_address[1]}{self.path}'

    def metadata(self):
        if time.monotonic()>=self.deadline:self._clear_player_state()
        if self.rec_lobbies is not None:
            self._rec_ticket=self.rec_lobbies.ticket(self.user_id,owner=self._rec_owner)
        return dict(implemented_world=False, expired=time.monotonic() >= self.deadline,
                    upgrades=self.upgrades, frames=self.frames, messages=self.messages,
                    payload_bytes=self.payload_bytes, closed_connections=self.closed_connections,
                    last_error=self.last_error, last_key_characters=self.last_key_characters,
                    last_key_padding=self.last_key_padding, envelope_kind=self.envelope_kind,
                    player_snapshot_received=self._seed is not None,
                    accepted_snapshots=self.accepted_snapshots,
                    duplicate_snapshots=self.duplicate_snapshots,rejected_messages=self.rejected_messages,
                    updated_snapshots=self.updated_snapshots,
                    match_sync_replies=self.match_sync_replies,match_sync_error=self.match_sync_error,
                    match_sync_shape=self.match_sync_shape,
                    hello_receipts=self.hello_receipts,
                    initial_player_objects=self.initial_player_objects,
                    userdata_replies=self.userdata_replies,
                    accepted_movements=self.accepted_movements,
                    movement_received=self._movement is not None,
                    unsupported_messages=self.unsupported_messages,
                    rec_entries=self.rec_entries,rec_receipts=self.rec_receipts,
                    rec_waiting=self._rec_ticket is not None,
                    rec_service=self.rec_lobbies.metadata() if self.rec_lobbies is not None else None,
                    application_events=list(self.application_events))

    def process_message(self,message):
        if time.monotonic()>=self.deadline:
            self._clear_player_state()
            return
        event={'bytes':len(message),'kind':None,'result':'rejected'}
        self.application_events.append(event)
        del self.application_events[:-8]
        if len(message)>=16 and struct.unpack_from('<I',message)[0]==len(message):
            kind=struct.unpack_from('<I',message,4)[0]
            self.envelope_kind=hex(kind)
            event['kind']=hex(kind)
            if kind==USERDATA_PACKET and self.userdata_apply_probe:
                try:
                    if (self._seed is None or not isinstance(self.match_sync_handler,MatchSyncSession)
                            or not self.match_sync_handler.registered
                            or self.match_sync_handler.options['user_id']!=self.user_id
                            or self.match_sync_handler.machine_id!=self.machine_id):
                        raise ValueError('registered player required')
                    reply=userdata_loopback(message,machine_id=self.machine_id,server_machine_id=self.hello_ack_sender)
                    self.userdata_replies+=1
                    event['result']='userdata-loopback'
                    return reply
                except (ValueError,TypeError):
                    self.rejected_messages+=1
                    event['failure']='userdata-validation'
                    return
            if kind==COMMAND_PACKET and self.rec_lobbies is not None:
                try:
                    if (self._seed is None or not isinstance(self.match_sync_handler,MatchSyncSession)
                            or not self.match_sync_handler.registered
                            or self.match_sync_handler.options['user_id']!=self.user_id
                            or self.match_sync_handler.machine_id!=self.machine_id):
                        raise ValueError('registered player required')
                    request=decode_rec_entry(message,self.machine_id)
                    self._rec_ticket=self.rec_lobbies.join(self.user_id,owner=self._rec_owner)
                    self.rec_entries+=1
                    self.rec_receipts+=1
                    event['result']='rec-entry-received'
                    # Receipt confirms a real queue reservation only. No match
                    # ID, successful host assignment or game start is invented.
                    return encode_decoded_request_ack(request,self.hello_ack_sender)
                except (ValueError,TypeError):
                    self.rejected_messages+=1
                    event['failure']='rec-entry-validation'
                    return
            if kind==MOVEMENT:
                try:
                    if (self._seed is None or not isinstance(self.match_sync_handler,MatchSyncSession)
                            or not self.match_sync_handler.registered
                            or self.match_sync_handler.options['user_id']!=self.user_id
                            or self.match_sync_handler.machine_id!=self.machine_id):
                        raise ValueError('registered player required')
                    self._movement=decode_movement(message,self.machine_id)
                    self.accepted_movements+=1
                    event['result']='movement'
                except (ValueError,TypeError):
                    self.rejected_messages+=1
                    event['failure']='movement-validation'
                return
            if kind==MATCH_SYNC and self.match_sync_handler is not None:
                shape=[]
                for offset in range(16,min(len(message)-15,16+64*16),16):
                    field,marker=struct.unpack_from('>II',message,offset)
                    if field==0:break
                    shape.append((hex(field),hex(marker)))
                    if field in (0x44ce41c4,0x5bb78c48) and marker==0x1423add2:
                        event['native-error' if field==0x44ce41c4 else 'command']=hex(
                            struct.unpack_from('>I',message,offset+8)[0])
                self.match_sync_shape={'sender_matches':struct.unpack_from('<Q',message,8)[0]==self.machine_id,
                                       'fields':shape}
                try:
                    reply=self.match_sync_handler(message)
                    self.match_sync_replies+=1
                    event['result']='match-reply'
                    return reply
                except (ValueError,TypeError) as error:
                    self.match_sync_error=str(error)
                    self.rejected_messages+=1
                    return
            if kind!=0xc1446436:
                self.unsupported_messages+=1
                event['result']='unsupported'
                return
        if self.user_id is None:return
        try:
            if len(message)>MAX_MESSAGE:raise ValueError('message too large')
            seed=decode_player_hello_seed(message,self.user_id)
            if seed.hello.sender_machine_id!=self.machine_id:raise ValueError('unexpected machine')
            # Request IDs and connection metadata can change on a retry.
            # Compare the validated archive itself, preserving revision order.
            digest=hashlib.sha256(encode_player_archive(seed.player)).digest()
            if self._seed is not None:
                if seed.player.object_id!=self._seed.player.object_id:
                    raise ValueError('registered player object changed')
                if seed.player.revision<self._seed.player.revision:
                    raise ValueError('stale player snapshot revision')
                if seed.player.revision==self._seed.player.revision:
                    if digest!=self._digest:raise ValueError('conflicting player snapshot revision')
                    self.duplicate_snapshots+=1
                    event['snapshot']='duplicate'
                else:
                    self._seed,self._digest=seed,digest
                    self.updated_snapshots+=1
                    self.accepted_snapshots+=1
                    event['snapshot']='updated'
            else:
                self._seed,self._digest=seed,digest
                self.accepted_snapshots+=1
                event['snapshot']='initial'
            event['result']='player-snapshot'
            if (self.hello_ack_sender is not None and
                    isinstance(self.match_sync_handler,MatchSyncSession) and
                    self.match_sync_handler.options['user_id']==self.user_id and
                    self.match_sync_handler.machine_id==self.machine_id and
                    self.match_sync_handler.registered):
                self.hello_receipts+=1
                ack=encode_decoded_request_ack(seed.hello.request_id,self.hello_ack_sender)
                if self.initial_player_snapshot:
                    # Return only the authenticated client's existing snapshot.
                    # No invented world fields, progression, IDs or player data.
                    packet=WorldObjectPacket(OBJECT_DATA,self.hello_ack_sender,
                        seed.player.object_id,PLAYER_OBJECT,encode_player_archive(seed.player))
                    data=encode_object_packet(packet)
                    if len(data)>MAX_MESSAGE:raise ValueError('initial player object exceeds stream limit')
                    self.initial_player_objects+=1
                    return ack,data
                return ack
        except (ValueError,TypeError) as error:
            self.rejected_messages+=1
            # Only fixed validation labels, never arbitrary payload/error text.
            labels={'unexpected machine':'machine-mismatch',
                    'HELLO outside native payload width':'hello-size',
                    'not one complete decoded HELLO':'not-hello',
                    'HELLO payload length mismatch':'hello-length',
                    'HELLO does not contain a player object':'hello-object-type',
                    'unsupported player schema fingerprint':'hello-schema',
                    'unsupported player HELLO container fields':'hello-container-fields',
                    'invalid player HELLO container':'hello-container',
                    'player object identity mismatch':'player-object-mismatch',
                    'registered player object changed':'registered-object-mismatch',
                    'stale player snapshot revision':'stale-revision',
                    'conflicting player snapshot revision':'conflicting-revision',
                    'player snapshot does not belong to authenticated user':'player-user-mismatch'}
            event['failure']=labels.get(str(error),'snapshot-validation')

    def service_actions(self):
        if time.monotonic()>=self.deadline:self._clear_player_state()

    def _clear_player_state(self):
        if self._rec_ticket is not None and self.rec_lobbies is not None:
            self.rec_lobbies.leave(self.user_id,owner=self._rec_owner)
        self._rec_ticket=None
        self._seed=self._digest=self._movement=None

    def begin_stream(self):
        self._clear_player_state()
        self._rec_owner=object()
        if isinstance(self.match_sync_handler,MatchSyncSession):
            self.match_sync_handler.registered=False

    def end_stream(self):
        self.begin_stream()

    def shutdown(self):
        self.stopping=True
        super().shutdown()

    def server_close(self):
        self._clear_player_state()
        super().server_close()
