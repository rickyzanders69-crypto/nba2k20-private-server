"""Partial code-derived scalar fixture reader; not a verified login decoder.

Only inline integer-like records are supported. Reject other records rather than
guessing their payload sizes. The result deliberately excludes scalar values.
"""
import struct

TAGS = {0x3D9E5089: "unsigned-like", 0x39132C3B: "signed-like"}
MAX_BYTES = 1024 * 1024


def inspect_fixture(data: bytes) -> list[dict]:
    """Validate the restricted scalar layout and return record metadata only."""
    if len(data) > MAX_BYTES:
        raise ValueError("fixture exceeds one MiB limit")
    if not data or len(data) % 16:
        raise ValueError("fixture must contain complete 16-byte records")
    result = []
    for offset in range(0, len(data), 16):
        record = data[offset:offset + 16]
        if record == bytes(16):
            if offset + 16 != len(data):
                raise ValueError("data follows zero terminator")
            return result
        field_id, marker = struct.unpack_from(">II", record)
        if marker not in TAGS:
            raise ValueError(f"unsupported record marker at offset {offset}")
        result.append({"offset": offset, "field_id": f"{field_id:08x}",
                       "kind": TAGS[marker]})
    raise ValueError("missing zero terminator")
