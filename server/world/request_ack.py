"""Native request-acknowledgment framing, before peer transport processing.

The native handler consumes a big-endian request ID inside a little-endian
VCONLINE envelope. Encoding an ACK does not initialize a player or world.
This module is deliberately not connected to the live negative discovery probe.
"""
import struct

REQUEST_ACK = 0xC2FF842B


def _qword(value):
    if type(value) is not int or not 0 <= value < 2**64:
        raise ValueError('identifier must fit an unsigned qword')
    return value


def encode_request_ack_payload(request_id: int) -> bytes:
    return struct.pack('>Q', _qword(request_id))


def decode_request_ack_payload(payload: bytes) -> int:
    if len(payload) != 8:
        raise ValueError('request acknowledgment requires exactly eight bytes')
    return struct.unpack('>Q', payload)[0]


def encode_decoded_request_ack(request_id: int, sender_machine_id: int) -> bytes:
    """Build a decoded message; this is NOT an encrypted UDP datagram."""
    payload = encode_request_ack_payload(request_id)
    return struct.pack('<IIQ', 16 + len(payload), REQUEST_ACK,
                       _qword(sender_machine_id)) + payload
