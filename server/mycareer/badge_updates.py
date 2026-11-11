"""Bounded native badge-change request decoder. Does not approve changes."""
import struct
from tools.scripts.response_fixture import _unwrap

SERVICE = 0x83B654D4
ROUTE = '/research/badge-update-probe'
NAME, PREVIOUS, TARGET = 0x3073A024, 0xA12DA731, 0x3D727B25
SAVE_ID = 0xD5E5F21D
COMMON = {SAVE_ID, 0x5EEDA966, 0x34DC552E, 0x4F63C5C3}


def parse_badge_changes(request):
    if not isinstance(request, bytes) or len(request) > 16384:
        raise ValueError('badge request exceeds bound')
    raw, _ = _unwrap(request)
    if not 16 <= len(raw) <= (94*3+5)*16 or len(raw)%16 or raw[-16:] != bytes(16):
        raise ValueError('invalid badge request framing')
    groups = {}
    for offset in range(0,len(raw)-16,16):
        field,marker = struct.unpack_from('>II',raw,offset)
        if field in COMMON:
            if marker != 0x3D9E5089:
                raise ValueError('invalid badge metadata type')
            value = struct.unpack_from('>Q',raw,offset+8)[0]
        elif field in (NAME,PREVIOUS,TARGET):
            if marker != 0x1423ADD2:
                raise ValueError('invalid badge change type')
            value = struct.unpack_from('>I',raw,offset+8)[0]
        else:
            raise ValueError('unknown badge request field')
        groups.setdefault(field,[]).append(value)
    if any(len(groups.get(field,[])) != 1 for field in COMMON):
        raise ValueError('invalid badge request metadata')
    count = len(groups.get(NAME,[]))
    if not 1 <= count <= 94 or any(len(groups.get(field,[])) != count for field in (PREVIOUS,TARGET)):
        raise ValueError('invalid badge change count')
    names = groups[NAME]
    if len(set(names)) != count or any(not name for name in names):
        raise ValueError('duplicate or empty badge name')
    changes = list(zip(names,groups[PREVIOUS],groups[TARGET]))
    if any(not before or not after or before == after for _,before,after in changes):
        raise ValueError('invalid badge level identifiers')
    return groups[SAVE_ID][0],changes
