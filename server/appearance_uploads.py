"""Opt-in, single-account research storage for native appearance uploads."""
import gzip
import hashlib
import io
import os
from pathlib import Path
import re
import struct
import tempfile
import zipfile
import zlib

from tools.scripts.response_fixture import inspect_response_fixture
from tools.scripts.profile_sync_fixture import result_records

IMAGE_CLASS = 0x272986AA
CHARACTER_CLASS = 0x2468CC9B
IMAGE_TYPES = {0xC96987AD, 0x8BB77A14, 0x4432BD4F, 0x7DA2DCD5,
               0xB5CBF168, 0x8EB8DB84}
TOKEN = re.compile(r'[0-9a-f]{64}')


def validate_png(data):
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('invalid appearance image')
    offset = 8
    first = True
    while offset + 12 <= len(data):
        length, kind = struct.unpack_from('>I4s', data, offset)
        end = offset + 12 + length
        if end > len(data):raise ValueError('truncated appearance image')
        body = data[offset + 8:end - 4]
        if zlib.crc32(kind + body) != struct.unpack_from('>I', data, end - 4)[0]:
            raise ValueError('appearance image checksum')
        if first:
            if kind != b'IHDR' or length != 13:raise ValueError('appearance image header')
            width, height = struct.unpack_from('>II', body)
            if not 0 < width <= 4096 or not 0 < height <= 4096:
                raise ValueError('appearance image dimensions')
            first = False
        if kind == b'IEND':
            if length or end != len(data):raise ValueError('appearance image trailer')
            return
        offset = end
    raise ValueError('incomplete appearance image')


def parse_appearance_upload(metadata, payload):
    if not 0 < len(payload) <= 1048576:raise ValueError('appearance size')
    report = inspect_response_fixture(metadata)
    if report['wrapper'] != 'raw':raise ValueError('appearance metadata wrapper')
    fields = {entry['field_id']: entry for entry in report['records']}
    if len(fields) != len(report['records']):raise ValueError('duplicate appearance field')
    def number(key, kind, fmt):
        entry = fields.get(key)
        if entry is None or entry['kind'] != kind:raise ValueError('appearance metadata type')
        return struct.unpack_from(fmt, metadata, entry['offset'] + 8)[0]
    category = number('c07f858d', 'identifier-dword', '>I')
    item_type = number('28c55c06', 'identifier-dword', '>I')
    if number('53d25be9', 'unsigned-qword', '>Q') != len(payload):
        raise ValueError('appearance size mismatch')
    if category == IMAGE_CLASS and item_type in IMAGE_TYPES:
        if payload.startswith(b'\x89PNG\r\n\x1a\n'):
            validate_png(payload)
            return 'png'
        # ACA960 names the generated texture for each native body group.
        # Tattoo uploads are ZIP containers holding one TXTR, not PNG images.
        texture_names = {0x8BB77A14: 'BigFaceCapture.TXTR',
                         0x4432BD4F: 'FaceTattoo.TXTR',
                         0x7DA2DCD5: 'ChestTattoo.TXTR',
                         0xB5CBF168: 'TorsoTattoo.TXTR',
                         0x8EB8DB84: 'LegsTattoo.TXTR'}
        try:
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                entries = archive.infolist()
                if (len(entries) != 1 or entries[0].filename != texture_names.get(item_type)
                    or entries[0].flag_bits & 1 or not 0 < entries[0].file_size <= 4194304):
                    raise ValueError('tattoo texture archive entry')
                texture = archive.read(entries[0])
                if not texture.startswith(b'PK\x03\x04'):
                    raise ValueError('invalid native tattoo texture')
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
            raise ValueError('invalid tattoo texture archive') from error
        return 'tattoo-texture'
    # This identifier varies with the generated character/build; it isn't a
    # product entitlement. The class and bounded archive structure identify it.
    if category == CHARACTER_CLASS and item_type != 0:
        try:
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                entries = archive.infolist()
                if not 1 <= len(entries) <= 64 or len({x.filename for x in entries}) != len(entries):
                    raise ValueError('appearance archive entries')
                if sum(x.file_size for x in entries) > 8388608:
                    raise ValueError('appearance archive expansion')
                for entry in entries:
                    if (entry.flag_bits & 1 or entry.is_dir() or
                        not re.fullmatch(r'[A-Za-z0-9_]+\.(?:TXTR|USERCHARACTERDATA_MORPH_DATA|USERCHARACTERDATA_JSON)', entry.filename)):
                        raise ValueError('appearance archive filename')
                    archive.read(entry)  # Verify each member's checksum; never extract paths.
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
            raise ValueError('invalid appearance archive') from error
        return 'zip'
    raise ValueError('unsupported appearance upload')


class LocalAppearanceUploads:
    """Immutable content objects, isolated from the main profile revision."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)

    def put(self, metadata, payload):
        parse_appearance_upload(metadata, payload)
        token = hashlib.sha256(payload).hexdigest()
        target = self.directory / token
        if target.exists():
            if target.read_bytes() != payload:raise ValueError('appearance object mismatch')
        else:
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as output:
                    temporary = Path(output.name)
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, target)
            finally:
                if temporary is not None:temporary.unlink(missing_ok=True)
        if self.read(token) != payload:raise OSError('appearance readback failed')
        text = token.encode('ascii') + b'\0'
        raw = result_records() + struct.pack('>IIii', 0xAF4F8020, 0x6E46752F, 0, len(text)) + bytes(16) + text
        return gzip.compress(raw, mtime=0)

    def read(self, token):
        if not TOKEN.fullmatch(token):raise ValueError('invalid appearance token')
        data = (self.directory / token).read_bytes()
        if len(data) > 1048576 or hashlib.sha256(data).hexdigest() != token:
            raise ValueError('appearance object mismatch')
        return data
