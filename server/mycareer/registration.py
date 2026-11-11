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
    def __init__(self, database, operation, *, creation_potential=None):
        if not isinstance(operation, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,96}', operation):
            raise ValueError('explicit local operation required')
        self.operation = operation
        self.creation_potential = creation_potential
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS registrations (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                operation TEXT NOT NULL UNIQUE, digest TEXT NOT NULL, build BLOB NOT NULL)''')
            connection.execute('''CREATE TABLE IF NOT EXISTS creation_potential_responses (
                operation TEXT PRIMARY KEY, records BLOB NOT NULL)''')
            connection.execute('''CREATE TABLE IF NOT EXISTS completed_creations (
                operation TEXT PRIMARY KEY)''')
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
                    additions = (self.creation_potential.records(build)
                                 if self.creation_potential is not None else b'')
                    sequence = connection.execute('INSERT INTO registrations(operation,digest,build) VALUES (?,?,?)',
                        (self.operation, digest, build)).lastrowid
                    if additions:
                        connection.execute('INSERT INTO creation_potential_responses VALUES (?,?)',
                                           (self.operation, additions))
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
            saved_additions = connection.execute(
                'SELECT records FROM creation_potential_responses WHERE operation=?',
                (self.operation,)).fetchone()
            completed = connection.execute('SELECT 1 FROM completed_creations WHERE operation=?',
                                           (self.operation,)).fetchone()
        if verified != (sequence, digest, build):
            raise OSError('registration readback failed')
        career_id = sequence + 1  # 0 and 1 are reserved in native save/import paths.
        if not 2 <= career_id <= 0x7FFFFFFFFFFFFFFF:
            raise ValueError('career identifier out of range')
        if self.creation_potential is not None and self.creation_potential.activate is not None:
            # Seed verified purchasing before acknowledging creation. If this
            # fails, a retry resumes the committed identity, never creates one.
            self.creation_potential.activate(career_id, build)
        # Native creation registers again with its assigned ID. Both creation
        # stages need the grant; sealing after normal career use prevents a
        # later registration from replacing existing badge allocation accounting.
        additions = saved_additions[0] if saved_additions and not completed else b''
        if additions and self.creation_potential is not None:
            additions = self.creation_potential.refresh_tuning(additions)
        return gzip.compress(result_records() + build + qword(SAVE_ID, career_id)
                             + additions + bytes(16), mtime=0)

    def complete_creation(self, career_id):
        self._registered_build(career_id)
        with closing(self._connect()) as connection:
            connection.execute('''INSERT OR IGNORE INTO completed_creations(operation)
                SELECT registrations.operation FROM registrations
                JOIN creation_potential_responses USING(operation)
                WHERE sequence=?''', (career_id-1,))
            connection.commit()

    def _registered_build(self, career_id):
        """Resolve an existing local career by its assigned identity, not creation operation."""
        if type(career_id) is not int or not 2 <= career_id <= 0x7fffffffffffffff:
            raise ValueError('unknown quote career')
        with closing(self._connect()) as connection:
            row = connection.execute(
                'SELECT sequence,digest,build FROM registrations WHERE sequence=?',
                (career_id-1,)).fetchone()
        if row is None or career_id != row[0]+1:
            raise ValueError('unknown quote career')
        if hashlib.sha256(row[2]).hexdigest() != row[1]:
            raise ValueError('invalid registered build')
        return row

    def attribute_names(self, career_id):
        """Validate the selected local career before serving a read-only quote."""
        build = self._registered_build(career_id)[2]
        return {struct.unpack_from('>I', build, offset+8)[0]
                for offset in range(0, len(build), 16)
                if struct.unpack_from('>I', build, offset)[0] == 0x68B693B2}

    def attribute_caps(self, career_id):
        """Native new-save request uses BDFE4551 for computed level caps."""
        row = self._registered_build(career_id)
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


class AutomaticCareerRegistration(LocalCareerRegistration):
    """Automatic creation lifecycle scoped to a server-established owner.

    A pending build survives retries/restarts. Normal career use seals it;
    a later creation, even with identical build data, gets a distinct identity.
    The owner must come from trusted server session context, never request data.
    This does not implement authentication or import zero-ID existing saves.
    """
    def __init__(self, database, owner, *, creation_potential=None):
        if not isinstance(owner,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,96}',owner):
            raise ValueError('trusted registration owner required')
        super().__init__(database,'automatic-bootstrap',creation_potential=creation_potential)
        self.owner=owner
        with closing(self._connect()) as connection:
            connection.execute('CREATE TABLE IF NOT EXISTS automatic_creations (owner TEXT NOT NULL, digest TEXT NOT NULL, operation TEXT NOT NULL UNIQUE, pending INTEGER NOT NULL, PRIMARY KEY(owner,digest,operation))')
            connection.execute('CREATE UNIQUE INDEX IF NOT EXISTS one_pending_build ON automatic_creations(owner,digest) WHERE pending=1')
            connection.commit()

    def register(self, request):
        import secrets
        build,claimed=parse_registration(request)
        digest=hashlib.sha256(build).hexdigest()
        with closing(self._connect()) as connection:
            connection.execute('BEGIN IMMEDIATE')
            if claimed in (0,1):
                row=connection.execute('SELECT operation FROM automatic_creations WHERE owner=? AND digest=? AND pending=1',(self.owner,digest)).fetchone()
                operation=row[0] if row else 'auto-'+secrets.token_hex(24)
                if row is None:
                    connection.execute('INSERT INTO automatic_creations VALUES (?,?,?,1)',(self.owner,digest,operation))
            else:
                row=connection.execute('SELECT a.operation FROM automatic_creations a JOIN registrations r ON r.operation=a.operation WHERE a.owner=? AND r.sequence=? AND r.digest=?',(self.owner,claimed-1,digest)).fetchone()
                if row is None:raise ValueError('unknown owned career identity')
                operation=row[0]
            connection.commit()
        # Do not mutate a shared operation property: concurrent players/builds
        # use independent adapters backed by the same atomic registry.
        return LocalCareerRegistration(self.database,operation,creation_potential=self.creation_potential).register(request)

    def _registered_build(self, career_id):
        row=super()._registered_build(career_id)
        with closing(self._connect()) as connection:
            owned=connection.execute('SELECT 1 FROM automatic_creations a JOIN registrations r ON r.operation=a.operation WHERE a.owner=? AND r.sequence=?',(self.owner,career_id-1)).fetchone()
        if owned is None:raise ValueError('unknown owned career identity')
        return row

    def complete_creation(self, career_id):
        self._registered_build(career_id)
        super().complete_creation(career_id)
        with closing(self._connect()) as connection:
            connection.execute('UPDATE automatic_creations SET pending=0 WHERE owner=? AND operation=(SELECT operation FROM registrations WHERE sequence=?)',(self.owner,career_id-1))
            connection.commit()
