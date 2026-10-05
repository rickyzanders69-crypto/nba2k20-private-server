# Offline service-array fixture validation

Status: synthetic structure validation only. No game-compatible login or service
response, recovered endpoint, authentication, or playable MyCAREER is established.

## Code basis

The binary decoder obtains the current field through 0x1cec630 at 0x1d86a32.
When that field exists, it extracts its element count from header+4 at
0x1d86a3c..a44 and uses that count as the setter index. The identifier branch
passes this index to 0x1ceed90 at 0x1d86c74; narrow-string branches pass it to
0x1cefa70 at 0x1d8703a/04c. Repeated records therefore append elements within
each field in encounter order. Service construction later selects one common
index across fields, as documented in login-service-consumer.md.

This allows the existing supported identifier/string records to represent
synthetic parallel arrays without inventing a separate array wire marker.

## Tool

`tools/scripts/service_fixture.py` provides `inspect_service_fixture(data)`.
It accepts a standalone raw or gzip-wrapped synthetic service collection and
uses the existing bounded response inspector. It checks the five fields required
by the reviewed local loader:

| Identifier | Required fixture kind |
| --- | --- |
| c493acfe | identifier-dword |
| 12bbf3ab | narrow-string |
| 0ef32000 | identifier-dword |
| a78a16c7 | narrow-string |
| 8bbc3f05 | identifier-dword |

Output contains wrapper, decoded size, service count, field kinds, and record
offsets in each field's encounter order. Output contains no service-ID values,
URI/method strings, credentials, or format values. The tool has no game-memory,
file-writing, or network operations. It uses only the Python standard library.

Exact five-field membership, matching nonempty lengths, and a maximum of 256
services are conservative tool policies. They are not established production
requirements or claims about malformed-input acceptance by the game. Extra
fields are rejected rather than silently interpreted. The tool does not validate
nonzero/unique service IDs, usable endpoints, method names, or format selectors.
It does not wrap the collection into a complete login response.

## Validation

Four new tests exercise independent synthetic binary fixtures: grouped versus
interleaved field order, gzip equivalence, value exclusion, missing/ragged arrays,
wrong types, extra fields, the service-count boundary, and invalid payload offsets.
All 19 repository tests passed. Fixtures contain invented local-only data and do
not connect to any service. Passing tests establishes the inspector's checks;
it does not establish successful decoding or service installation by the game.

Next useful work: trace production use of the remaining identifier field
0x0ef32000 and the format selector, then validate any outer login envelope entirely
offline before considering an isolated live experiment.
