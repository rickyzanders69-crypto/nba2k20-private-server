"""Initial native relay admission, separate from world hosting.

This component does not advertise a world, forward gameplay or initialize
players. Credentials must be issued by the local directory, never taken from
an official service. Invalid credentials receive no reply.
"""
import hmac
import struct
from dataclasses import dataclass


def _unsigned(value, bits):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError('value outside unsigned field width')
    return value


@dataclass(frozen=True, repr=False)
class RelayAdmission:
    channel: int
    session_word: int
    token: bytes
    match_id: int

    def __post_init__(self):
        _unsigned(self.channel, 16)
        _unsigned(self.session_word, 32)
        _unsigned(self.match_id, 64)
        if type(self.token) is not bytes or len(self.token) != 16:
            raise ValueError('relay token requires exactly 16 bytes')


def decode_connect_request(datagram: bytes) -> RelayAdmission:
    """Decode the 32-byte VCONLINE_RELAY::Connect request only."""
    if len(datagram) != 32:
        raise ValueError('relay connect requires exactly 32 bytes')
    header, session, token, match = struct.unpack('>II16sQ', datagram)
    # Type 0, flags 0, eleven-bit size 32, and a sixteen-bit channel.
    if header & 0xffff0000 != 32 << 16:
        raise ValueError('not a relay connect request')
    return RelayAdmission(header & 0xffff, session, token, match)


def encode_connect_request(admission: RelayAdmission) -> bytes:
    return struct.pack('>II16sQ', (32 << 16) | admission.channel,
                       admission.session_word, admission.token, admission.match_id)


def encode_connect_reply(admission: RelayAdmission) -> bytes:
    """Native type-1, zero-status reply echoing the channel and match ID.

    The second word is reserved here: the observed Connect validation does
    not inspect it. This does not establish its meaning for later packets.
    """
    return struct.pack('>IIIQ', (1 << 29) | (20 << 16) | admission.channel,
                       0, 0, admission.match_id)


def admit_connect(datagram: bytes, expected: RelayAdmission) -> bytes | None:
    """A bounded credential check with no state change on failed admission."""
    try:
        actual = decode_connect_request(datagram)
    except (ValueError, struct.error):
        return None
    token_matches = hmac.compare_digest(actual.token, expected.token)
    if (not token_matches or actual.channel != expected.channel
            or actual.session_word != expected.session_word
            or actual.match_id != expected.match_id):
        return None
    return encode_connect_reply(expected)
