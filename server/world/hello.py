"""Decode a world HELLO after peer transport has produced a plain message.

This is a protocol component, not a network listener or a world initializer.
Do not log the returned payload or identifiers: they can contain player data.
"""
import struct
from dataclasses import dataclass

HELLO = 0xC1446436
ENVELOPE = struct.Struct('<IIQ')
OBJECT_REQUEST = struct.Struct('>QQIIH')
MAX_HELLO_PAYLOAD = 65535


@dataclass(frozen=True, repr=False)
class WorldHello:
    sender_machine_id: int
    request_id: int
    object_id: int
    object_type: int
    object_version: int
    payload: bytes

    @property
    def schema_fingerprint(self):
        """Native layout signature, distinct from the archive revision."""
        return self.object_version

    def metadata(self):
        return {'kind': 'world-hello', 'payload_bytes': len(self.payload),
                'sender_present': self.sender_machine_id != 0,
                'object_present': self.object_id != 0}


def decode_world_hello(message: bytes) -> WorldHello:
    """Require one complete HELLO; reject other packet types and extra data."""
    minimum = ENVELOPE.size + OBJECT_REQUEST.size
    if not minimum <= len(message) <= minimum + MAX_HELLO_PAYLOAD:
        raise ValueError('HELLO outside native payload width')
    total, kind, sender = ENVELOPE.unpack_from(message)
    if total != len(message) or kind != HELLO:
        raise ValueError('not one complete decoded HELLO')
    request, object_id, object_type, version, size = OBJECT_REQUEST.unpack_from(message, ENVELOPE.size)
    if size != len(message) - minimum:
        raise ValueError('HELLO payload length mismatch')
    return WorldHello(sender, request, object_id, object_type, version,
                      bytes(message[minimum:]))
