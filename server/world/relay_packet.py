"""Native eight-byte relay wrapper around a decoded application message.

Only broadcast/data packet kinds 3 and 4 are handled here. The second word is
preserved as an opaque session word; no encryption or reliability is inferred.
"""
import struct
from dataclasses import dataclass

from server.world.relay_admission import _unsigned


@dataclass(frozen=True, repr=False)
class RelayPacket:
    kind: int
    flags: int
    channel: int
    session_word: int
    payload: bytes


def encode_relay_packet(packet: RelayPacket) -> bytes:
    _unsigned(packet.channel, 16)
    _unsigned(packet.session_word, 32)
    _unsigned(packet.flags, 2)
    if type(packet.kind) is not int or packet.kind not in (3, 4):
        raise ValueError('unsupported relay data kind')
    if type(packet.payload) is not bytes or len(packet.payload) > 2039:
        raise ValueError('relay packet exceeds eleven-bit length')
    size = 8 + len(packet.payload)
    header = ((packet.kind << 29) | (packet.flags << 27)
              | (size << 16) | packet.channel)
    return struct.pack('>II', header, packet.session_word) + packet.payload


def decode_relay_packet(datagram: bytes) -> RelayPacket:
    if not 8 <= len(datagram) <= 2047:
        raise ValueError('relay packet outside native length width')
    header, session_word = struct.unpack_from('>II', datagram)
    size = (header >> 16) & 0x7ff
    kind = header >> 29
    if size != len(datagram) or kind not in (3, 4):
        raise ValueError('invalid relay data header')
    return RelayPacket(kind, (header >> 27) & 3, header & 0xffff,
                       session_word, bytes(datagram[8:]))


def decode_client_receive(datagram: bytes, channel: int) -> bytes:
    """Mirror ReceivePacket's channel/zero-flags data-delivery boundary."""
    _unsigned(channel, 16)
    packet = decode_relay_packet(datagram)
    if packet.channel != channel or packet.flags:
        raise ValueError('relay packet cannot be delivered to this client')
    return packet.payload
