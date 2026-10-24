"""Bounded local name syntax experiment; no official moderation equivalence."""
import gzip
import re
import struct

from tools.scripts.response_fixture import _unwrap, inspect_response_fixture


def name_validation_response(request):
    if len(request) > 4096:
        raise ValueError('name request exceeds bound')
    decoded, _ = _unwrap(request)
    if len(decoded) > 4096:
        raise ValueError('expanded name request exceeds bound')
    report = inspect_response_fixture(decoded)
    names = []
    for record in report['records']:
        if record['field_id'] != '6e46752f':
            continue
        if record['kind'] != 'narrow-string':
            raise ValueError('unsupported name encoding')
        start = record['payload_offset']
        raw = decoded[start:start + record['payload_bytes']]
        if not raw.endswith(b'\0') or b'\0' in raw[:-1]:
            raise ValueError('invalid name terminator')
        names.append(raw[:-1])
    if not 1 <= len(names) <= 2:
        raise ValueError('expected one or two names')
    records = struct.pack('>IIII', 0xE3920695, 0x1423ADD2, 0x504521A8, 0)
    for name in names:
        accepted = bool(re.fullmatch(rb"[A-Za-z'. -]{1,20}", name)
                        and re.search(rb'[A-Za-z]', name))
        records += struct.pack('>IIII', 0x6E46752F, 0x6314DB26, int(accepted), 0)
    return gzip.compress(records + bytes(16), mtime=0)
