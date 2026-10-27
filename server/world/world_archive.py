"""Structural codec for TKWORLD_SERVEROBJECT_WORLD's native archive.

Field meanings and valid initialization values are not yet established. Field
bytes are preserved, not fabricated defaults. This is not a world initializer.
"""
import struct
from dataclasses import dataclass

from server.world.relay_admission import _unsigned

# Native field order, separate presence bits, raw byte widths. Index 10 is a
# length-prefixed byte buffer whose native destination holds 128 bytes.
FIELD_WIDTHS = (4, 2, 2, 4, 4, 4, 4, 4, 4, 1, None, 8, 4)


@dataclass(frozen=True, repr=False)
class WorldArchive:
    object_id: int
    secondary_id: int
    fields: tuple[bytes | None, ...]

    @property
    def revision(self):
        """Monotonic object revision; secondary_id is the legacy wire name."""
        return self.secondary_id


def encode_world_archive(archive: WorldArchive) -> bytes:
    _unsigned(archive.object_id, 64)
    _unsigned(archive.secondary_id, 64)
    if type(archive.fields) is not tuple or len(archive.fields) != 13:
        raise ValueError('world archive requires thirteen field slots')
    flags = 0
    parts = []
    for index, (value, width) in enumerate(zip(archive.fields, FIELD_WIDTHS)):
        if value is None:
            continue
        if type(value) is not bytes:
            raise ValueError('world fields must be raw bytes or absent')
        flags |= 1 << (15-index)
        if width is None:
            if len(value) > 128:
                raise ValueError('world byte buffer exceeds native capacity')
            parts.append(struct.pack('<I', len(value)))
        elif len(value) != width:
            raise ValueError('world field has wrong native width')
        parts.append(value)
    return struct.pack('>QQH', archive.object_id, archive.secondary_id, flags) + b''.join(parts)


def decode_world_archive(data: bytes) -> WorldArchive:
    if not 18 <= len(data) <= 18 + sum(w or 0 for w in FIELD_WIDTHS) + 4 + 128:
        raise ValueError('world archive outside supported native size')
    object_id, secondary_id, flags = struct.unpack_from('>QQH', data)
    if flags & 7:
        raise ValueError('nonzero unused presence bits')
    offset = 18
    fields = []
    for index, width in enumerate(FIELD_WIDTHS):
        if not flags & (1 << (15-index)):
            fields.append(None)
            continue
        if width is None:
            if offset + 4 > len(data):
                raise ValueError('truncated world byte-buffer length')
            width = struct.unpack_from('<I', data, offset)[0]
            offset += 4
            if width > 128:
                raise ValueError('world byte buffer exceeds native capacity')
        if offset + width > len(data):
            raise ValueError('truncated world field')
        fields.append(bytes(data[offset:offset+width]))
        offset += width
    if offset != len(data):
        raise ValueError('unexpected world archive trailing bytes')
    return WorldArchive(object_id, secondary_id, tuple(fields))
