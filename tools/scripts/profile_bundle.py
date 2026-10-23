"""Partial, read-only bundle structure inspector; no game validity claim.

Offsets derive from F28300 in the recorded PC build. Bounds and size limits
are inspector policy. Does not decompress, load, write or expose payload data.
"""
import struct

MAX_BYTES = 16 * 1024 * 1024


def inspect_profile_bundle(data: bytes) -> dict:
    if not 24 <= len(data) <= MAX_BYTES:
        raise ValueError("bundle size outside inspection bounds")
    if data[:4] != b'BNH"':
        raise ValueError("unrecognized bundle signature")
    table_end = 8 + struct.unpack_from("<I", data, 4)[0]
    if not 24 <= table_end <= len(data):
        raise ValueError("invalid declared table end")
    section_count = struct.unpack_from("<H", data, 0x14)[0]
    offset = 24
    sections = []
    for _ in range(section_count):
        if offset + 0x3C > table_end:
            raise ValueError("truncated section descriptor")
        extra = struct.unpack_from("<I", data, offset + 4)[0]
        next_offset = offset + 0x3C + extra
        if next_offset > table_end:
            raise ValueError("section extension exceeds declared table")
        relative, length = struct.unpack_from("<II", data, offset + 0x1C)
        start = offset + 0x3C + relative
        if start > len(data) or length > len(data) - start:
            raise ValueError("section payload outside bundle")
        sections.append({"descriptor_offset": offset,
                         "section_id": f"{struct.unpack_from('<I', data, offset + 8)[0]:08x}",
                         "extension_bytes": extra,
                         "payload_offset": start, "payload_bytes": length,
                         "flag_38": data[offset + 0x38]})
        offset = next_offset
    return {"file_bytes": len(data), "declared_table_end": table_end,
            "section_count": section_count, "sections": sections,
            "unparsed_table_bytes": table_end - offset,
            "validation": "partial structure only; payload semantics unverified"}
