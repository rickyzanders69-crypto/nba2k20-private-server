"""Structural player archive codec; nested appearance archives stay opaque.

This preserves the native field slots and their byte contents. It does not
validate the nested compressed archives, assign ownership or initialize a
Neighborhood player. Never treat decoding as authorization to spawn a player.
"""
import struct
from dataclasses import dataclass

from server.world.relay_admission import _unsigned

# First 91 scalar field widths in native presence order.
_SCALAR_PREFIX = (
    8,8,8,8,4,4,4,1,1,4,2,1,1,4,4,4,4,4,4,4,4,4,1,1,1,1,1,1,1,
    4,4,4,4,4,4,4,4,4,4,4,1,1,1,1,1,1,1,1,1,1,1,1,1,1,4,4,1,1,1,1,
    2,2,2,2,2,2,2,2,1,1,1,1,1,1,1,1,1,4,4,8,2,1,1,1,1,1,1,4,1,1,1,
)
_SCALAR_SUFFIX = (1,4,4,1,1,1,1,8,8,16,4,4,4,4,8,4,4)
MAX_ARCHIVE_BYTES = 1024 * 1024
# Descriptors: fixed byte width, or (element width, maximum element count).
# Nested archives have a four-byte byte-count prefix. They are preserved as
# opaque compressed bytes; their decompressed schemas are a separate boundary.
FIELD_LAYOUT = (
    *_SCALAR_PREFIX,
    (1,128), (2,20), (2,20),
    *((1,MAX_ARCHIVE_BYTES),)*5,
    *(8,)*6, 1,
    *((1,MAX_ARCHIVE_BYTES),)*31,
    *((1,MAX_ARCHIVE_BYTES),)*4,
    *_SCALAR_SUFFIX,
    (1,256),
)
FIELD_COUNT = 159
PRESENCE_BYTES = 20
NESTED_ARCHIVE_INDICES = frozenset((*range(94,99), *range(106,137),139))


@dataclass(frozen=True, repr=False)
class PlayerArchive:
    object_id: int
    secondary_id: int
    fields: tuple[bytes | None, ...]

    @property
    def revision(self):
        """Monotonic object revision; secondary_id is the legacy wire name."""
        return self.secondary_id

    def metadata(self):
        return {'kind':'player-archive',
                'present_fields':sum(value is not None for value in self.fields),
                'opaque_nested_fields':sum(self.fields[i] is not None
                                            for i in NESTED_ARCHIVE_INDICES)}


def encode_player_archive(archive: PlayerArchive) -> bytes:
    _unsigned(archive.object_id,64)
    _unsigned(archive.secondary_id,64)
    if type(archive.fields) is not tuple or len(archive.fields) != FIELD_COUNT:
        raise ValueError('player archive requires 159 field slots')
    flags=0
    parts=[]
    total=16+PRESENCE_BYTES
    for index,(value,layout) in enumerate(zip(archive.fields,FIELD_LAYOUT)):
        if value is None:
            continue
        if type(value) is not bytes:
            raise ValueError('player fields must be raw bytes or absent')
        flags |= 1 << (159-index)
        if isinstance(layout,int):
            if len(value)!=layout:
                raise ValueError('player scalar field has wrong native width')
        else:
            width,limit=layout
            if len(value)%width or len(value)//width>limit:
                raise ValueError('player variable field exceeds supported capacity')
            parts.append(struct.pack('<I',len(value)//width))
            total+=4
        total+=len(value)
        if total>MAX_ARCHIVE_BYTES:
            raise ValueError('player archive exceeds resource limit')
        parts.append(value)
    return struct.pack('>QQ',archive.object_id,archive.secondary_id)+flags.to_bytes(20,'big')+b''.join(parts)


def decode_player_archive(data: bytes, *, zero_padded_capacity=None) -> PlayerArchive:
    if not 36<=len(data)<=MAX_ARCHIVE_BYTES:
        raise ValueError('player archive outside supported size')
    object_id,secondary_id=struct.unpack_from('>QQ',data)
    flags=int.from_bytes(data[16:36],'big')
    if flags&1:
        raise ValueError('nonzero unused player presence bit')
    offset=36
    fields=[]
    for index,layout in enumerate(FIELD_LAYOUT):
        if not flags & (1 << (159-index)):
            fields.append(None)
            continue
        if isinstance(layout,int):
            size=layout
        else:
            if offset+4>len(data):
                raise ValueError('truncated player field count')
            count=struct.unpack_from('<I',data,offset)[0]
            offset+=4
            width,limit=layout
            if count>limit:
                raise ValueError('player field count exceeds supported capacity')
            size=count*width
        if size>len(data)-offset:
            raise ValueError('truncated player field')
        fields.append(bytes(data[offset:offset+size]))
        offset+=size
    # The observed HELLO container sends a zero-filled 2048-byte allocation,
    # including unused capacity. Standalone archives remain exact-length.
    padded=(type(zero_padded_capacity) is int and
            len(data)==zero_padded_capacity and not any(data[offset:]))
    if offset!=len(data) and not padded:
        raise ValueError('unexpected player archive trailing bytes')
    return PlayerArchive(object_id,secondary_id,tuple(fields))
