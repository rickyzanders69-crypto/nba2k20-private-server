"""Full-object and object-update messages after transport decoding.

The inner serialized object is intentionally opaque until its native schema is
implemented. These envelopes alone cannot create a working player or world.
"""
import struct
from dataclasses import dataclass

from server.world.relay_admission import _unsigned

OBJECT_DATA = 0x7c24729c
OBJECT_UPDATE = 0x3f54ae01
WORLD_OBJECT = 0x7594419f
PLAYER_OBJECT = 0x2c5d2702
ENVELOPE = struct.Struct('<IIQ')
DATA_HEADER = struct.Struct('>QII')
UPDATE_HEADER = struct.Struct('>QIH')
# Service resource limit, not a recovered native maximum for full objects.
MAX_FULL_OBJECT_BYTES = 1024 * 1024


@dataclass(frozen=True, repr=False)
class WorldObjectPacket:
    kind: int
    sender_machine_id: int
    object_id: int
    object_type: int
    payload: bytes

    def metadata(self):
        return {'kind': 'object-data' if self.kind == OBJECT_DATA else 'object-update',
                'payload_bytes': len(self.payload)}


def encode_object_packet(packet: WorldObjectPacket) -> bytes:
    _unsigned(packet.sender_machine_id, 64)
    _unsigned(packet.object_id, 64)
    _unsigned(packet.object_type, 32)
    if type(packet.payload) is not bytes:
        raise ValueError('serialized object must be bytes')
    if packet.kind == OBJECT_DATA:
        header = DATA_HEADER
        limit = MAX_FULL_OBJECT_BYTES
    elif packet.kind == OBJECT_UPDATE:
        header = UPDATE_HEADER
        limit = 65535
    else:
        raise ValueError('unsupported object packet kind')
    if len(packet.payload) > limit:
        raise ValueError('serialized object exceeds supported size')
    body = header.pack(packet.object_id, packet.object_type, len(packet.payload)) + packet.payload
    return ENVELOPE.pack(ENVELOPE.size + len(body), packet.kind,
                         packet.sender_machine_id) + body


def decode_object_packet(message: bytes) -> WorldObjectPacket:
    if not ENVELOPE.size <= len(message) <= ENVELOPE.size + DATA_HEADER.size + MAX_FULL_OBJECT_BYTES:
        raise ValueError('object message outside supported size')
    total, kind, sender = ENVELOPE.unpack_from(message)
    if total != len(message):
        raise ValueError('not one complete decoded object message')
    if kind == OBJECT_DATA:
        header = DATA_HEADER
    elif kind == OBJECT_UPDATE:
        header = UPDATE_HEADER
    else:
        raise ValueError('unsupported object message kind')
    if len(message) < ENVELOPE.size + header.size:
        raise ValueError('truncated object header')
    identifier, object_type, size = header.unpack_from(message, ENVELOPE.size)
    payload = bytes(message[ENVELOPE.size + header.size:])
    if size != len(payload):
        raise ValueError('object payload length mismatch')
    return WorldObjectPacket(kind, sender, identifier, object_type, payload)
