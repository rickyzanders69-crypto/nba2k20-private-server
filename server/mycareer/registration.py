"""Single-operation local build registration; not career-progress/cloud storage.

The operator supplies a unique operation for each intentionally new test save.
No inferred build digest is used as a player identity. No production auth.
"""
from collections import Counter
from contextlib import closing
import gzip
import hashlib
from pathlib import Path
import re
import sqlite3
import struct

from tools.scripts.response_fixture import _unwrap
from tools.scripts.profile_sync_fixture import result_records, qword

QWORD = 0x3D9E5089
IDENTIFIER = 0x1423ADD2
SAVE_ID = 0xD5E5F21D
SCHEMA = {
    0x1263FFD0: (QWORD, 1), 0x34DC552E: (QWORD, 1),
    0x4F63C5C3: (QWORD, 1), 0x5EEDA966: (QWORD, 1),
    0x68B693B2: (IDENTIFIER, 24), 0x801F78B9: (IDENTIFIER, 1),
    0x87258423: (QWORD, 1), 0x92F5E6FC: (IDENTIFIER, 1),
    0x9803AB6B: (QWORD, 24), 0xA517A20C: (IDENTIFIER, 1),
    0xB043A83D: (IDENTIFIER, 1), 0xBDFE4551: (QWORD, 24),
    0xD466A799: (QWORD, 1), SAVE_ID: (QWORD, 1), 0xF73592C7: (QWORD, 1),
}
# These common transport fields have not been identified; never persist/echo
# them as build data. The callback's build fields are retained unchanged.
OMIT = {0x34DC552E, 0x4F63C5C3, 0x5EEDA966, SAVE_ID}


def parse_registration(data):
    if len(data) > 65536:
        raise ValueError('registration exceeds bound')
    body, _ = _unwrap(data)
    if len(body) != 85 * 16 or body[-16:] != bytes(16):
        raise ValueError('unexpected registration framing')
    groups = {}
    counts = Counter()
    for offset in range(0, len(body)-16, 16):
        record = body[offset:offset+16]
        field, marker = struct.unpack_from('>II', record)
        if field not in SCHEMA or marker != SCHEMA[field][0]:
            raise ValueError('unexpected registration field')
        if marker == IDENTIFIER:
            # Native identifier readers consume the first dword of the inline
            # eight-byte slot. The remaining word is not guaranteed zero by
            # native serialization; exclude it from persistence/retry identity.
            record = record[:12] + bytes(4)
        counts[field] += 1
        groups.setdefault(field, []).append(record)
    if counts != Counter({field: count for field, (_, count) in SCHEMA.items()}):
        raise ValueError('unexpected field multiplicity')
    names = [struct.unpack_from('>I', record, 8)[0] for record in groups[0x68B693B2]]
    if 0 in names or len(set(names)) != 24:
        raise ValueError('attribute names must be distinct')
    claimed_id = struct.unpack_from('>Q', groups[SAVE_ID][0], 8)[0]
    build = b''.join(record for field in sorted(groups) if field not in OMIT
                     for record in groups[field])
    return build, claimed_id


def validated_build(data):
    build, claimed_id = parse_registration(data)
    if claimed_id not in (0, 1):
        raise ValueError('only unregistered builds supported; import is separate')
    return build


class LocalCareerRegistration:
    def __init__(self, database, operation):
        if not isinstance(operation, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,96}', operation):
            raise ValueError('explicit local operation required')
        self.operation = operation
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS registrations (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                operation TEXT NOT NULL UNIQUE, digest TEXT NOT NULL, build BLOB NOT NULL)''')
            connection.commit()

    def _connect(self):
        connection = sqlite3.connect(self.database, timeout=10)
        connection.execute('PRAGMA synchronous=FULL')
        return connection

    def register(self, request):
        build, claimed_id = parse_registration(request)
        digest = hashlib.sha256(build).hexdigest()
        with closing(self._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                row = connection.execute('SELECT sequence,digest,build FROM registrations WHERE operation=?',
                                         (self.operation,)).fetchone()
                if row is None:
                    if claimed_id not in (0, 1):
                        raise ValueError('unknown registered career identity')
                    sequence = connection.execute('INSERT INTO registrations(operation,digest,build) VALUES (?,?,?)',
                        (self.operation, digest, build)).lastrowid
                else:
                    sequence, previous_digest, previous_build = row
                    if claimed_id not in (0, 1, sequence+1):
                        raise ValueError('registered career identity does not match operation')
                    if previous_digest != digest or previous_build != build:
                        raise ValueError('operation already belongs to another build')
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        # Reopen and verify the committed record before constructing SUCCESS.
        with closing(self._connect()) as connection:
            verified = connection.execute('SELECT sequence,digest,build FROM registrations WHERE operation=?',
                                          (self.operation,)).fetchone()
        if verified != (sequence, digest, build):
            raise OSError('registration readback failed')
        career_id = sequence + 1  # 0 and 1 are reserved in native save/import paths.
        if not 2 <= career_id <= 0x7FFFFFFFFFFFFFFF:
            raise ValueError('career identifier out of range')
        return gzip.compress(result_records() + build + qword(SAVE_ID, career_id) + bytes(16), mtime=0)

    def attribute_names(self, career_id):
        """Validate this controlled operation before serving a read-only quote."""
        with closing(self._connect()) as connection:
            row = connection.execute('SELECT sequence,digest,build FROM registrations WHERE operation=?',
                                     (self.operation,)).fetchone()
        if row is None or career_id != row[0]+1:
            raise ValueError('unknown quote career')
        build = row[2]
        if hashlib.sha256(build).hexdigest() != row[1]:
            raise ValueError('invalid registered build')
        return {struct.unpack_from('>I', build, offset+8)[0]
                for offset in range(0, len(build), 16)
                if struct.unpack_from('>I', build, offset)[0] == 0x68B693B2}

    def attribute_caps(self, career_id):
        """Native new-save request uses BDFE4551 for computed level caps."""
        with closing(self._connect()) as connection:
            row = connection.execute('SELECT sequence,digest,build FROM registrations WHERE operation=?',
                                     (self.operation,)).fetchone()
        if row is None or career_id != row[0]+1 or hashlib.sha256(row[2]).hexdigest()!=row[1]:
            raise ValueError('invalid registered career')
        groups = {}
        for offset in range(0,len(row[2]),16):
            field,marker = struct.unpack_from('>II',row[2],offset)
            if field in (0x68B693B2,0xBDFE4551):
                groups.setdefault(field,[]).append(struct.unpack_from('>I' if marker==IDENTIFIER else '>Q',row[2],offset+8)[0])
        if len(groups.get(0x68B693B2,[]))!=24 or len(groups.get(0xBDFE4551,[]))!=24:
            raise ValueError('invalid registered caps')
        if any(not 0<=cap<=75 for cap in groups[0xBDFE4551]):
            raise ValueError('registered cap out of range')
        return row[1],dict(zip(groups[0x68B693B2],groups[0xBDFE4551]))
