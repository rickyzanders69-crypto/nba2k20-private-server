"""Synthetic login subset checks, not authentication or a complete game response."""

import struct

from tools.scripts.response_fixture import _unwrap, inspect_response_fixture
from tools.scripts.service_fixture import build_demo_fixture, inspect_service_fixture

FIELDS = {"e3920695": "identifier-dword", "da780e45": "unsigned-qword",
          "b5017d25": "bytes"}


def build_demo_login_fixture() -> bytes:
    """Invented offline session value and demo services; never send to the game."""
    services = build_demo_fixture()
    return (struct.pack(">IIII", 0xE3920695, 0x1423ADD2, 0x504521A8, 0)
            + struct.pack(">IIQ", 0xDA780E45, 0x3D9E5089, 1)
            + struct.pack(">IIii", 0xB5017D25, 0x36182E83, 0, len(services))
            + bytes(16) + services)


def inspect_login_subset_fixture(data: bytes) -> dict:
    """Check only three traced fields and their restricted nested service shape.

    Single occurrences and exact field membership are conservative tool policy.
    The game has additional consumers not represented here. No values are returned.
    """
    body, wrapper = _unwrap(data)
    report = inspect_response_fixture(body)
    fields = {}
    for record in report["records"]:
        field_id = record["field_id"]
        if field_id not in FIELDS:
            raise ValueError("additional login field unsupported by subset")
        if field_id in fields:
            raise ValueError("duplicate login subset field unsupported")
        if record["kind"] != FIELDS[field_id]:
            raise ValueError("login subset field has unexpected type")
        fields[field_id] = record
    if fields.keys() != FIELDS.keys():
        raise ValueError("required login subset field missing")
    result_offset = fields["e3920695"]["offset"] + 8
    if struct.unpack_from(">I", body, result_offset)[0] != 0x504521A8:
        raise ValueError("login subset result does not meet traced comparison")
    key_offset = fields["da780e45"]["offset"] + 8
    if not struct.unpack_from(">Q", body, key_offset)[0]:
        raise ValueError("login subset session value fails nonzero check")
    services = fields["b5017d25"]
    start, size = services["payload_offset"], services["payload_bytes"]
    nested = inspect_service_fixture(body[start:start + size])
    return {"wrapper": wrapper, "decoded_bytes": len(body),
            "game_compatible": False, "scope": "three-field-synthetic-subset",
            "result_comparison_passed": True, "session_nonzero_check_passed": True,
            "services": nested}
