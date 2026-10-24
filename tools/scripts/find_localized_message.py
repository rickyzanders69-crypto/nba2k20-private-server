"""Locate exact UTF-16 text in one bounded local ZIP resource; never extract files."""
import argparse
import io
import json
import struct
from pathlib import Path
import zipfile

MAX_SEGMENT = 32 * 1024 * 1024
MAX_RESOURCE = 32 * 1024 * 1024


def resolve_grouped_ids(data, offsets, index_offset, strings_offset):
    """Inspect the recorded sorted-ID / uint24 character-offset block layout.

    Explicit offsets are required: this is not an automatic resource decoder.
    Stop at the final partial block; following bytes belong to another index.
    """
    if not 0 <= index_offset < strings_offset < len(data) or strings_offset % 2:
        raise ValueError("invalid index/string region")
    target = set(offsets)
    if any(offset < strings_offset or (offset-strings_offset) % 2 for offset in target):
        raise ValueError("invalid text offsets")
    found = {offset: [] for offset in offsets}
    previous = -1
    total = 0
    cursor = index_offset
    while cursor + 64 <= strings_offset:
        count = struct.unpack_from("<I", data, cursor)[0]
        if not 1 <= count <= 8:
            raise ValueError("invalid grouped index count")
        for slot in range(count):
            key = struct.unpack_from("<I", data, cursor+4+slot*4)[0]
            value_offset = cursor+36+slot*3
            char_offset = int.from_bytes(data[value_offset:value_offset+3], "little")
            location = strings_offset + char_offset*2
            if key <= previous or location+2 > len(data):
                raise ValueError("index order or text bounds mismatch")
            previous = key
            total += 1
            if location in found:
                found[location].append(f"{key:08x}")
        cursor += 64
        if count < 8:
            return {"entry_count": total, "index_end": cursor,
                    "matches": [{"resource_byte_offset": offset, "lookup_ids": found[offset]}
                                for offset in offsets]}
    raise ValueError("no final partial index block")


def locate(container, offset, length, text, *, member="TEXT.VCLOCALIZEDATA",
           index_offset=None, strings_offset=None):
    if type(offset) is not int or type(length) is not int or offset < 0 or not 0 < length <= MAX_SEGMENT:
        raise ValueError("invalid bounded segment")
    if not isinstance(text, str) or not text or len(text) > 512 or "\0" in text:
        raise ValueError("bounded nonempty text required")
    needle = text.encode("utf-16-le") + bytes(2)
    with Path(container).open("rb") as stream:
        stream.seek(0, 2)
        if offset + length > stream.tell():
            raise ValueError("segment exceeds file")
        stream.seek(offset)
        segment = stream.read(length)
    with zipfile.ZipFile(io.BytesIO(segment)) as archive:
        matches = [item for item in archive.infolist() if item.filename == member]
        if len(matches) != 1:
            raise ValueError("expected one exact resource member")
        info = matches[0]
        if info.is_dir() or info.flag_bits & 1 or not 0 < info.file_size <= MAX_RESOURCE:
            raise ValueError("unsupported or oversized resource")
        with archive.open(info) as incoming:
            data = incoming.read(MAX_RESOURCE + 1)
        if len(data) != info.file_size or len(data) > MAX_RESOURCE:
            raise ValueError("resource length mismatch")
    offsets = []
    start = 0
    while True:
        found = data.find(needle, start)
        if found < 0:
            break
        if found % 2 == 0 and (found == 0 or data[found-2:found] == bytes(2)):
            offsets.append(found)
        start = found + 1
    result = {"member": member, "resource_bytes": len(data), "match_count": len(offsets),
            "resource_byte_offsets": offsets,
            "limitation": "resource locations/IDs do not establish a runtime rejection or working backend"}
    if (index_offset is None) != (strings_offset is None):
        raise ValueError("both index and string offsets required")
    if index_offset is not None:
        result["grouped_index"] = resolve_grouped_ids(data, offsets, index_offset, strings_offset)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("container", type=Path)
    parser.add_argument("--offset", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--length", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--text", required=True)
    parser.add_argument("--index-offset", type=lambda value: int(value, 0))
    parser.add_argument("--strings-offset", type=lambda value: int(value, 0))
    args = parser.parse_args()
    try:
        result = locate(args.container, args.offset, args.length, args.text,
                        index_offset=args.index_offset, strings_offset=args.strings_offset)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as error:
        parser.error(type(error).__name__ + ": cannot inspect bounded resource")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
