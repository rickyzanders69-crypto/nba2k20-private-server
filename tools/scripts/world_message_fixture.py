"""Inspect the decoded VCONLINE message envelope, not encrypted UDP traffic.

Native send routine 1F0D8D0 builds a little-endian 16-byte length/type/sender
header before transport processing. Keep application payloads opaque. This
helper neither sends packets nor invents world acknowledgments.
"""
import struct

MAX_MESSAGE_BYTES = 64 * 1024
HEADER = struct.Struct('<IIQ')


def inspect_world_message(data: bytes) -> dict:
    """Return framing metadata only, excluding sender IDs and payload contents."""
    if not HEADER.size <= len(data) <= MAX_MESSAGE_BYTES:
        raise ValueError('decoded message outside bounded size')
    declared, kind, sender = HEADER.unpack_from(data)
    if declared != len(data):
        raise ValueError('decoded message length does not match envelope')
    return {'message_bytes': declared, 'packet_type': f'{kind:08x}',
            'sender_present': sender != 0, 'payload_bytes': declared - HEADER.size}
