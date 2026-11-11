"""Offline shape checks for synthetic service arrays; no game compatibility claim."""

import struct

from tools.scripts.response_fixture import inspect_response_fixture

# The five fields required by LoadLocalServiceConfigurations, identified by code.
# Names and production values remain unknown. Additional fields are unsupported.
SERVICE_FIELDS = {
    "c493acfe": "identifier-dword",
    "12bbf3ab": "narrow-string",
    "0ef32000": "identifier-dword",
    "a78a16c7": "narrow-string",
    "8bbc3f05": "identifier-dword",
}
MAX_SERVICES = 256


def build_demo_fixture() -> bytes:
    """Build two invented local-only entries, never a production service table.

    This fixture contains no credentials and does not implement game endpoints.
    Numeric values and strings are synthetic even where marker framing is traced.
    """
    return _build_entries(((1, b"/research/demo/one"),
                           (2, b"/research/demo/two")))


def build_account_service_fixture() -> bytes:
    """Code-derived GetAccountData ID with a deliberately invented loopback route.

    Provides routing only; does not define a successful account-data response.
    """
    return _build_entries(((0x010A933A, b"http://127.0.0.1:20218/research/account-data"),))


def build_account_sync_routing_fixture() -> bytes:
    """Research routing only: account plus code-derived user-data enumeration.

    No profile response, upload, download or deletion operation is implemented.
    The new URI is invented; its response schema needs independent validation.
    """
    return _build_entries((
        (0x010A933A, b"http://127.0.0.1:20218/research/account-data"),
        (0x8C8B8BF4, b"http://127.0.0.1:20218/research/userdata-enumerate"),
    ))


def build_download_probe_routing_fixture() -> bytes:
    """Three loopback routes for a deliberately invalid profile download probe."""
    return _build_entries((
        (0x010A933A, b"http://127.0.0.1:20218/research/account-data"),
        (0x8C8B8BF4, b"http://127.0.0.1:20218/research/userdata-enumerate"),
        (0xCA7A1109, b"http://127.0.0.1:20218/research/userdata-download"),
    ))


def _build_entries(entries) -> bytes:
    entries = tuple(entries)
    identifiers = [identifier for identifier, _ in entries]
    # The native loader removes an existing entry and then dereferences it
    # when a service ID appears twice. Reject duplicates before sending login.
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("duplicate service identifier")
    records = []
    payload = bytearray()
    for service_id, uri in entries:
        values = (service_id, uri, 0, b"POST", 0xB6C95773)
        for (field_id, kind), value in zip(SERVICE_FIELDS.items(), values):
            identifier = int(field_id, 16)
            if kind == "identifier-dword":
                records.append(struct.pack(">IIII", identifier, 0x1423ADD2,
                                           value, 0))
            else:
                text = value + b"\0"
                records.append(struct.pack(">IIii", identifier, 0x6E46752F,
                                           len(payload), len(text)))
                payload.extend(text)
    return b"".join(records) + bytes(16) + payload


def inspect_service_fixture(data: bytes) -> dict:
    """Validate a five-field parallel-array fixture and return only metadata.

    Exact fields, equal positive lengths, and the service limit are tool policy.
    No URI, method, service identifier value, or format value is validated here.
    Input is a standalone decoded service collection, not a full login response.
    """
    report = inspect_response_fixture(data)
    fields = {field_id: [] for field_id in SERVICE_FIELDS}
    for record in report["records"]:
        field_id = record["field_id"]
        if field_id not in fields:
            raise ValueError("additional service field unsupported")
        if record["kind"] != SERVICE_FIELDS[field_id]:
            raise ValueError("service field has an unexpected type")
        fields[field_id].append(record["offset"])
        if len(fields[field_id]) > MAX_SERVICES:
            raise ValueError("service count exceeds fixture limit")
    lengths = {len(offsets) for offsets in fields.values()}
    if len(lengths) != 1 or 0 in lengths:
        raise ValueError("required service arrays must have equal positive lengths")
    count = lengths.pop()
    return {
        "wrapper": report["wrapper"],
        "decoded_bytes": report["decoded_bytes"],
        "service_count": count,
        "fields": {field_id: {"kind": SERVICE_FIELDS[field_id],
                              "record_offsets": offsets}
                   for field_id, offsets in fields.items()},
    }
