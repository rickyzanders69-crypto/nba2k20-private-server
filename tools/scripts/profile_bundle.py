"""Partial, read-only bundle structure inspector; no game validity claim.

Offsets derive from F28300 in the recorded PC build. Bounds and size limits
are inspector policy. Does not decompress, load, write or expose payload data.
"""
import struct
import zlib

MAX_BYTES = 16 * 1024 * 1024
CHECKSUM_SUFFIX = b"$!/UiZ133tHax0r@SRSLY!"


def prepare_userdata_candidate(decoded_local_bundle: bytes) -> bytes:
    """Copy a validated local section under the online registration ID.

    Both registrations use schema 3308480/extent 461C8 in the recorded build.
    This is a research candidate, not proof of online semantic compatibility.
    Input must already be decoded; no filesystem or game writes are performed.
    """
    report = inspect_profile_bundle(decoded_local_bundle, verify_checksums=True)
    if report["section_count"] != 1 or report["sections"][0]["section_id"] != "1ffd2365":
        raise ValueError("expected exactly one local userdata section")
    candidate = bytearray(decoded_local_bundle)
    struct.pack_into("<I", candidate,
                     report["sections"][0]["descriptor_offset"] + 8, 0x01B49992)
    inspect_profile_bundle(bytes(candidate), verify_checksums=True)
    return bytes(candidate)


def inspect_profile_bundle(data: bytes, *, verify_checksums=False) -> dict:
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
        if data[offset:offset + 4] != b"BNDL":
            raise ValueError("unrecognized section signature")
        extra = struct.unpack_from("<I", data, offset + 4)[0]
        next_offset = offset + 0x3C + extra
        if next_offset > table_end:
            raise ValueError("section extension exceeds declared table")
        relative, length = struct.unpack_from("<II", data, offset + 0x1C)
        start = offset + 0x3C + relative
        if start > len(data) or length > len(data) - start:
            raise ValueError("section payload outside bundle")
        checksum_report = None
        if verify_checksums:
            checksum_report = {}
            # F3E114: primary span is always checked; auxiliary spans only
            # when nonempty. Relative offsets start after the fixed descriptor.
            for name, span_offset, crc_offset, required in (
                ("primary", 0x1C, 0x24, True),
                ("auxiliary_0c", 0x0C, 0x18, False),
                ("auxiliary_28", 0x28, 0x30, False),
            ):
                relative, count = struct.unpack_from("<II", data, offset + span_offset)
                if not required and not count:
                    continue
                begin = offset + 0x3C + relative
                if begin > len(data) or count > len(data) - begin:
                    raise ValueError("checksum span outside bundle")
                actual = zlib.crc32(data[begin:begin + count])
                actual = zlib.crc32(CHECKSUM_SUFFIX, actual) & 0xFFFFFFFF
                stored = struct.unpack_from("<I", data, offset + crc_offset)[0]
                if actual != stored:
                    raise ValueError("section checksum mismatch")
                checksum_report[name] = True
        sections.append({"descriptor_offset": offset,
                         "section_id": f"{struct.unpack_from('<I', data, offset + 8)[0]:08x}",
                         "extension_bytes": extra,
                         "payload_offset": start, "payload_bytes": length,
                         "flag_38": data[offset + 0x38]})
        if checksum_report is not None:
            sections[-1]["checksums"] = checksum_report
        offset = next_offset
    return {"file_bytes": len(data), "declared_table_end": table_end,
            "section_count": section_count, "sections": sections,
            "unparsed_table_bytes": table_end - offset,
            "validation": "partial structure only; payload semantics unverified"}
