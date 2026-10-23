"""Synthetic download framing experiment; deliberately not a usable profile.

No profile input is accepted. Proposed metadata-prefix plus stream framing
requires live verification; this module alone establishes no compatibility.
"""
import gzip
import struct

INVALID_PROFILE = b"INVALID-PROFILE-FRAMING-PROBE"


def build_enumeration_probe() -> bytes:
    records = [struct.pack(">IIII", 0xE3920695, 0x1423ADD2, 0x504521A8, 0)]
    for field, value in ((0xBCA73CB1, 1), (0x38144069, len(INVALID_PROFILE)),
                         (0xCAB9AB81, 1)):
        records.append(struct.pack(">IIQ", field, 0x3D9E5089, value))
    return gzip.compress(b"".join(records) + bytes(16), mtime=0)


def build_download_probe() -> tuple[dict, bytes]:
    metadata = gzip.compress(struct.pack(">IIII", 0xE3920695, 0x1423ADD2,
                                         0x504521A8, 0)
                             + struct.pack(">IIQ", 0x53D25BE9, 0x3D9E5089,
                                           len(INVALID_PROFILE))
                             + bytes(16), mtime=0)
    body = metadata + INVALID_PROFILE
    return {"Content-Type": "application/octet-stream",
            "Content-Length": str(len(body)),
            "VCFIELDLIST_SIZE": str(len(metadata))}, body
