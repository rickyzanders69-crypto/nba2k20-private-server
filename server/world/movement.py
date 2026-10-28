"""Compact native player movement, bound to an authenticated stream identity.

The native sender emits three truncated signed coordinates, a quantized heading
byte, two opaque state codes and packed flags. No simulation or rebroadcast is
implied by structural decoding; opaque state meanings remain unverified.
"""
import struct
from dataclasses import dataclass
from server.world.hello import ENVELOPE
from server.world.relay_admission import _unsigned

MOVEMENT=0x8C9E1CCE
MOVEMENT_BODY=struct.Struct('>hhhBIHB')


@dataclass(frozen=True,repr=False)
class MovementSample:
    x: int
    y: int
    z: int
    heading_byte: int
    state_code: int
    auxiliary_code: int
    flags: int


def decode_movement(message,expected_machine_id):
    _unsigned(expected_machine_id,64)
    if not expected_machine_id:raise ValueError('authenticated machine required')
    if len(message)!=ENVELOPE.size+MOVEMENT_BODY.size:
        raise ValueError('invalid movement message size')
    total,kind,sender=ENVELOPE.unpack_from(message)
    if total!=len(message) or kind!=MOVEMENT or sender!=expected_machine_id:
        raise ValueError('movement framing or ownership mismatch')
    return MovementSample(*MOVEMENT_BODY.unpack_from(message,ENVELOPE.size))
