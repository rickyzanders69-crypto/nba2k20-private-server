"""Offline shape checks for synthetic service arrays; no game compatibility claim."""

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
