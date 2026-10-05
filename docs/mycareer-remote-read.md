# MyCAREER remote read paths — October 5, 2026

Status: read-only code inspection and offline toolkit validation. No live enumerate
or download request was invoked, no successful server response was captured, and no
save data was read or changed. RVAs apply to the recorded executable hash.

## Request and result checks

Exact diagnostics identify download RunTask at 0x1425500 and enumerate RunTask at
0x1425800. Both obtain a manager through 0x1ef5550 and request an object through
its virtual slot +0x68:

| Operation | Request identifier | Virtual call RVA | Result getter RVA |
| --- | --- | --- | --- |
| Download | 0x9516d8ab | 0x142554c | 0x1425750 |
| Enumerate | 0xba5ebe12 | 0x142584b | 0x1425a2e |

Both later call 0x1f06ac0, check its numeric result, then get field 0xe3920695 via
0x1ced060 and require 0x504521a8. Separate user-abort branches exist.
The original request names, manager virtual target and endpoint path remain
unresolved. Operation labels do not imply an HTTP GET method.

Download inserts qword field 0x67267fb1 from task+0x40 at 0x1425678. It supplies a
buffer/capacity derived from task+0x48/+0x50 to the request helper. The later success
branch sets task state+0x54 to 3 at 0x14257c0. This does not establish the career
file's format, checksum or post-download validation.

## Enumerate response consumers

After its SUCCESS result, enumerate obtains count field 0x7eddfc4d via qword getter
0x1ced400 at 0x1425ab9. It caps that count to the task's caller-provided capacity
at +0x48 and stores the selected count at +0x50. For each index it reads:

| Identifier | Call RVA | Destination within 24-byte output slot |
| --- | --- | --- |
| 0x67267fb1 | 0x1425af0, qword getter | +0 |
| 0x620144f4 | 0x1425b05, qword getter | +8 |
| 0xc3ccd0ad | 0x1425b20, indexed getter | +16 |

Zero selected count skips the loop and reaches task state 3 at 0x1425b4d. This
is code-derived enumeration behavior, not proof that an empty list unlocks career
creation. Field names and complete wire representations for repeated/indexed
values remain unknown. The reviewed partial response inspector does not yet
implement numeric arrays; do not claim this schema is supported by its tests.

## Validation performed

All 15 existing toolkit tests passed on this checkpoint. They cover offline metadata,
restricted scalar/binary fixtures, bounds, malformed references and gzip handling.
They do not execute these MyCAREER methods or validate an accepted game response.
The game remained responding during code inspection. No upload/delete method ran.

## Next controlled test gate

Resolve the manager's virtual request target for identifiers 0x9516d8ab/0xba5ebe12,
recover indexed numeric wire framing, and identify the download buffer's downstream
reader. Only then prepare response fixtures for an isolated local exchange. Record
request/result codes and returned list structure independently from career gameplay.
A successful download still needs save-format validation before any profile uses it.
