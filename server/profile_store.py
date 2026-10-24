"""Single-profile loopback research storage; no account authorization or gameplay."""
import hashlib
import os
from pathlib import Path
import re
import tempfile
import threading

from tools.scripts.profile_bundle import inspect_profile_bundle

MAX_UPLOAD_BYTES = 1024 * 1024


def validate_online_bundle(data):
    report = inspect_profile_bundle(data, verify_checksums=True)
    if report['section_count'] != 1 or report['sections'][0]['section_id'] != '01b49992':
        raise ValueError('expected exactly one online userdata section')


class LocalProfileStore:
    """Retain immutable bundle revisions and atomically select the current one."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.objects = self.directory / 'objects'
        if self.objects.is_symlink():
            raise ValueError('object directory must not be a symbolic link')
        self.objects.mkdir(exist_ok=True)
        self.index = self.directory / 'current'
        self.lock = threading.RLock()
        self.read()  # Reject corrupt existing state before accepting requests.

    @staticmethod
    def _bounded_read(path, maximum):
        with path.open('rb') as incoming:
            data = incoming.read(maximum + 1)
        if len(data) > maximum:
            raise ValueError('stored file exceeds bound')
        return data

    def read(self):
        with self.lock:
            if not self.index.exists():
                return None
            pointer = self._bounded_read(self.index, 65)
            if not re.fullmatch(rb'[0-9a-f]{64}\n', pointer):
                raise ValueError('invalid current revision')
            digest = pointer[:64].decode('ascii')
            data = self._bounded_read(self.objects / (digest + '.bundle'), MAX_UPLOAD_BYTES)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('stored revision hash mismatch')
            validate_online_bundle(data)
            return data

    def _atomic_file(self, target, data):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='wb', dir=target.parent,
                                             prefix='.pending-', delete=False) as outgoing:
                temporary = Path(outgoing.name)
                outgoing.write(data)
                outgoing.flush()
                os.fsync(outgoing.fileno())
            if self._bounded_read(temporary, len(data)) != data:
                raise OSError('temporary storage verification failed')
            os.replace(temporary, target)
            temporary = None
            if self._bounded_read(target, len(data)) != data:
                raise OSError('committed storage verification failed')
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def put(self, data):
        data = bytes(data)
        if not 0 < len(data) <= MAX_UPLOAD_BYTES:
            raise ValueError('invalid upload size')
        validate_online_bundle(data)
        digest = hashlib.sha256(data).hexdigest()
        with self.lock:
            target = self.objects / (digest + '.bundle')
            if target.exists():
                if self._bounded_read(target, MAX_UPLOAD_BYTES) != data:
                    raise ValueError('existing revision mismatch')
            else:
                self._atomic_file(target, data)
            self._atomic_file(self.index, (digest + '\n').encode('ascii'))
            if self.read() != data:
                raise OSError('profile commit readback failed')
