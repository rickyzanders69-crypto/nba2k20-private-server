"""Code-derived partial response inspector. No game interoperability established.

Inspect raw or single-member gzip synthetic buffers; return metadata, never values.
Unknown types fail closed. Limits and canonical terminators are tool policy, not
claims about the game's acceptance of every malformed buffer.
"""
import struct
import zlib

MAX_BYTES = 1024 * 1024
INLINE = {
    0x3D9E5089: "unsigned-qword",
    0x39132C3B: "signed-qword",
    0x1423ADD2: "identifier-dword",
    0x6314DB26: "boolean-dword",
    0xB7EA1CD0: "float-dword",
    0x320B919B: "network-address",
}
REFERENCED = {
    0x36182E83: ("bytes", 1),
    0x6E46752F: ("narrow-string", 1),
    # Native 1D878B2 writes UTF-16BE and a BYTE length, including the terminator.
    0x7A4D534C: ("wide-string", 1),
}


def _unwrap(data: bytes) -> tuple[bytes, str]:
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds one MiB limit")
    if not data.startswith(b"\x1f\x8b"):
        return data, "raw"
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        output = decoder.decompress(data, MAX_BYTES + 1)
    except zlib.error as error:
        raise ValueError("invalid gzip fixture") from error
    if len(output) > MAX_BYTES or decoder.unconsumed_tail:
        raise ValueError("expanded fixture exceeds one MiB limit")
    if not decoder.eof:
        raise ValueError("truncated gzip fixture")
    if decoder.unused_data:
        raise ValueError("trailing data or multiple gzip members unsupported")
    return output, "gzip"


def inspect_response_fixture(data: bytes, *, allow_unterminated_wide=False) -> dict:
    """Return reviewed record metadata from a limited synthetic response buffer."""
    body, wrapper = _unwrap(data)
    records = []
    offset = 0
    while offset + 16 <= len(body):
        field_id, marker = struct.unpack_from(">II", body, offset)
        if field_id == 0:
            if body[offset:offset + 16] != bytes(16):
                raise ValueError("noncanonical zero-identifier terminator")
            payload_base = offset + 16
            break
        if marker not in INLINE and marker not in REFERENCED:
            raise ValueError(f"unsupported marker at offset {offset}")
        records.append((offset, field_id, marker))
        offset += 16
    else:
        raise ValueError("missing or truncated record-table terminator")

    result = []
    for offset, field_id, marker in records:
        item = {"offset": offset, "field_id": f"{field_id:08x}",
                "marker": f"{marker:08x}"}
        if marker in INLINE:
            item["kind"] = INLINE[marker]
        else:
            kind, width = REFERENCED[marker]
            relative, count = struct.unpack_from(">ii", body, offset + 8)
            size = count * width
            if kind == "wide-string" and count % 2:
                raise ValueError("wide string byte length must be even")
            if relative < 0 or count < 0 or relative > len(body) - payload_base:
                raise ValueError("payload reference outside buffer")
            start = payload_base + relative
            if size > len(body) - start:
                raise ValueError("payload reference exceeds buffer")
            if count and kind == "narrow-string" and b"\0" not in body[start:start + size]:
                raise ValueError("narrow string lacks bounded terminator")
            if count and kind == "wide-string" and not allow_unterminated_wide:
                if not any(body[j:j + 2] == bytes(2)
                           for j in range(start, start + size, 2)):
                    raise ValueError("wide string lacks bounded terminator")
            item.update(kind=kind, payload_offset=start, payload_bytes=size)
        result.append(item)
    if not any(marker in REFERENCED for _, _, marker in records) and payload_base != len(body):
        raise ValueError("unreferenced payload unsupported for inline-only fixture")
    return {"wrapper": wrapper, "decoded_bytes": len(body),
            "payload_base": payload_base, "records": result}
