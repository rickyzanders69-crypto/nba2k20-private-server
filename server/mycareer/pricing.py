"""Local attribute quote experiment. Quotes never authorize a purchase.

The native callback consumes cumulative prices and differences adjacent entries.
The user-selected server policy is 100 VC per point, not the original 2K table.
"""
import gzip
import struct

from tools.scripts.profile_sync_fixture import qword, result_records
from tools.scripts.response_fixture import _unwrap

VC_PER_POINT = 100
NAME = 0x68B693B2
LEVEL = 0x6DBE0EA3
SAVE_ID = 0xD5E5F21D
QWORD = 0x3D9E5089
IDENTIFIER = 0x1423ADD2
COMMON = {SAVE_ID, 0x34DC552E, 0x4F63C5C3, 0x5EEDA966}


def attribute_price_response(request, registry):
    if len(request) > 65536:
        raise ValueError('price request exceeds bound')
    raw, _ = _unwrap(request)
    if not 16 <= len(raw) <= (24 * 2 + 4 + 1) * 16 or len(raw) % 16 or raw[-16:] != bytes(16):
        raise ValueError('unexpected price framing')
    groups = {}
    for offset in range(0, len(raw)-16, 16):
        field, marker = struct.unpack_from('>II', raw, offset)
        expected = IDENTIFIER if field == NAME else QWORD
        if field not in COMMON | {NAME, LEVEL} or marker != expected:
            raise ValueError('unexpected price field')
        value = struct.unpack_from('>I' if marker == IDENTIFIER else '>Q', raw, offset+8)[0]
        groups.setdefault(field, []).append(value)
    names, levels = groups.get(NAME, []), groups.get(LEVEL, [])
    if not 1 <= len(names) <= 24 or len(names) != len(levels) or len(set(names)) != len(names):
        raise ValueError('invalid price attributes')
    if any(len(groups.get(field, [])) != 1 for field in COMMON):
        raise ValueError('invalid price metadata')
    allowed = registry.attribute_names(groups[SAVE_ID][0])
    if not set(names) <= allowed or any(level > 75 for level in levels):
        raise ValueError('invalid price attribute or level')
    records = [result_records()]
    for name, level in zip(names, levels):
        records.extend((struct.pack('>IIII', NAME, IDENTIFIER, name, 0),
                        qword(LEVEL, level), qword(0x3526DBFB, 75)))
        for target in range(75):
            # Target zero is the no-upgrade baseline. Charging it adds one
            # extra point to the native cart (25 points displayed as 2600 VC).
            cumulative = target * VC_PER_POINT
            records.extend((qword(0x50496459, target),
                            qword(0x3D9CE069, cumulative),
                            qword(0xE9FCBD20, cumulative)))
    return gzip.compress(b''.join(records) + bytes(16), mtime=0)
