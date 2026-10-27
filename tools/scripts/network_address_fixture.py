"""Code-derived VCNetworkAddress record codec for offline protocol work.

The reviewed decoder consumes one big-endian dword and two big-endian words.
For the relay path, the dword is IPv4, the first word is the UDP port,
and the second word is the packed relay channel (see server.world.relay_endpoint).
This module neither opens sockets nor advertises a working world session.
"""
import struct
from dataclasses import dataclass

NETWORK_ADDRESS_MARKER = 0x320B919B


@dataclass(frozen=True)
class NetworkAddressParts:
    address_word: int
    first_word: int
    second_word: int

    def __post_init__(self):
        for value, maximum in ((self.address_word, 0xFFFFFFFF),
                               (self.first_word, 0xFFFF),
                               (self.second_word, 0xFFFF)):
            if type(value) is not int or not 0 <= value <= maximum:
                raise ValueError('address component outside native width')


def encode_network_address(field_id: int, parts: NetworkAddressParts) -> bytes:
    """Encode one record; callers add the normal field-list terminator."""
    if type(field_id) is not int or not 0 < field_id <= 0xFFFFFFFF:
        raise ValueError('field identifier must be a nonzero dword')
    if not isinstance(parts, NetworkAddressParts):
        raise TypeError('typed address components required')
    return struct.pack('>IIIHH', field_id, NETWORK_ADDRESS_MARKER,
                       parts.address_word, parts.first_word, parts.second_word)


def decode_network_address(record: bytes) -> tuple[int, NetworkAddressParts]:
    """Decode exactly one typed record without interpreting endpoint semantics."""
    if len(record) != 16:
        raise ValueError('network-address record must be exactly 16 bytes')
    field, marker, address, first, second = struct.unpack('>IIIHH', record)
    if not field or marker != NETWORK_ADDRESS_MARKER:
        raise ValueError('not a typed network-address record')
    return field, NetworkAddressParts(address, first, second)
