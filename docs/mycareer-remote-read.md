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

## Request-manager dispatch follow-up

Manager accessor 0x1ef5550 selects one of two objects: global+0x20 when flag+0x68
is zero, or global+0x28 otherwise. Its constructor path 0x1ef5050 constructs the
first object through 0x1ef5670 and stores it at global+0x20 (0x1ef51f8).
That constructor stores vtable image RVA 0x2b99c38. Reading the relocated image
vtable's slot +0x68 gives code RVA 0x1ef7ef0. This establishes the normal constructed
object's target; the alternate object's virtual target and active runtime selection
were not sampled. No live object/session contents were read.

The reviewed target 0x1ef7ef0 has these prerequisites before creating a request:

- Internal initialized-state members must exist and receiver+0x88 must be zero.
- Receiver+0x60 must be nonzero; zero returns error 0x4b69c76b at 0x1ef7f79.
- Requested identifier is looked up through 0x1ef7460 at 0x1ef7fa2. A missing
  service entry returns 0x4221af76 at 0x1ef7fb2.
- A successful match supplies the service object to request constructor 0x1ef5f40
  at 0x1ef800c. The concrete endpoint still depends on that entry's data.

The dispatcher inserts qword fields 0x31783019 and 0x7f6cc3e0 from manager+0x60
and +0x68, and string field 0x6051b188 from manager+0x70 at 0x1ef805a,
0x1ef807d and 0x1ef80a0. Those members are set by the login-related call to
0x1ef8290 described in login-service-consumer.md. Field names and credential
semantics are unresolved. No values were extracted, fabricated, or transmitted.

This connects MyCAREER request creation to the previously reviewed service
installation path. A save-list fixture alone cannot test this prerequisite chain:
request creation can fail before any server exchange. Next work must resolve the
matching service entries and request construction's endpoint/method mapping, then
verify login acceptance and service state in an isolated experiment.

## Endpoint and format construction follow-up

The request constructor 0x1ef5f40 copies the selected service entry into the request's
field collection via 0x1cebab0 at 0x1ef60b0. It does not contain a literal MyCAREER
endpoint. The reviewed setup path 0x1f06ca0 consumes that configuration:

| Identifier | Call RVA | Check/role |
| --- | --- | --- |
| 0xc493acfe | 0x1f06d2a | Nonzero identifier triggers service-manager preparation through 0x1ef8590 |
| 0xa78a16c7 | 0x1f06d79 | String-returning getter; null causes error 0xfb6a64ab |
| 0x12bbf3ab | 0x1f06da9 | String-returning getter; null causes error 0xa04a27e1 |
| 0x8bbc3f05 | 0x1f06f47 | Format selector later passed to encoder dispatch at 0x1f07005 |

CRC-32 of URI matches 0x12bbf3ab. No exact standalone URI name was found in the
selected image scan, so the name is a candidate; the string consumption is confirmed.
The other required string's original name is unresolved. A selected transformation
path references `{0}?x={1}`; the actual transformed contents were not read.

At 0x1f07827 setup invokes transport routine 0x1d76bc0. The formatted URL
is its sixth argument and reaches request+0xa8. The string from 0xa78a16c7
is its seventh argument and reaches request+0xb0, then WinHttpOpenRequest's
HTTP-method argument. The complete trace below corrects the earlier argument
numbering and establishes these roles without recovering career-specific values.

The encoder selector maps to reviewed binary/JSON branches, but the selected value
for MyCAREER enumerate/download has not been observed. Do not assume these operations
use the same format as /Session/login. Headers include Content-Type, Vc-Request-Id,
Content-Length and optional Range paths in the shared setup code; not every header
path is established as active for either career operation.

The concrete endpoint is therefore configuration-derived. Next gate: recover the
matching enumerate/download service entry's static/default source or a correlated
service configuration response; complete the request+0xa8 transport trace. No endpoint
URL or selected HTTP method value, or live-compatible MyCAREER response, is established by these notes.

## Runtime service-entry presence — October 5, 2026

A bounded, read-only metadata check of the running game (PID 64732) followed the
manager-global pointer at image RVA 0x680c2a0, its selection flag and the selected
object's service-list links. It did not read session-key values, endpoint contents,
account/profile data, or saves. No methods were invoked or process memory written.

The selected manager was the normal +0x20 object, and its vtable RVA was 0x2b99c38,
matching the constructor-based dispatch trace. Its list head at manager+0x58 existed,
but the next link returned immediately to the head: zero service entries. Thus
identifiers 0xba5ebe12 (enumerate) and 0x9516d8ab (download) were absent in this
snapshot. This is current-state evidence, not proof that every failed login or
installation always has an empty list. It supplies no missing endpoint values.

A filename inventory of the installation found no plain files matching *servic*,
*.json, *.cfg or *.ini. Packed assets were not exhaustively searched or unpacked;
absence of a plain file is not proof that no built-in configuration exists.
A raw immediate search in the running code found the career request IDs at their
reviewed callers; it did not establish an embedded endpoint table. Dynamic hashes,
packed data and other sections remain possible sources.

Result: no actual career service entry was recovered. The current manager cannot
supply its endpoint because the list is empty. Next work must recover/reconstruct
the login-provided service table's schema and independently validate routing values,
or locate a supported static source. Invented URLs or guessed service records must
not be presented as recovered entries or working compatibility.

## Completed transport argument trace and correction

The earlier transport paragraph misnumbered stack arguments and left the method
role unresolved. The complete trace establishes these roles:

- The 0x12bbf3ab string (stored at rbp+0x30 at 0x1f06dae) enters the formatted
  URL path. The formatted string is the sixth argument at caller rsp+0x28
  (0x1f0781d), not the fifth argument. Transport 0x1d76bc0 reads it at its
  adjusted rsp+0x88 (0x1d76c26), passes it to constructor 0x1d7d320, and stores
  it at request+0xa8. HTTP setup 0x1d970f7..7142 converts that URL to wide
  characters; 0x1d971ff calls the URL-cracking import. The URL suffix becomes
  WinHttpOpenRequest's object-name argument.
- The 0xa78a16c7 string is stored at rbp+0x98 at 0x1f06d7e, then supplied as
  the seventh argument at caller rsp+0x30 (0x1f07818). Transport forwards it
  at 0x1d76ca5..cad into request setup 0x1d7e590. That routine copies it into
  request+0xb0 at 0x1d7e61d..642. HTTP setup loads that member at 0x1d97241,
  converts it through 0x1ce3a90, and passes it as the second argument to
  WinHttpOpenRequest at 0x1d9727e (IAT RVA 0x2054870). Its HTTP-method role
  is therefore confirmed by call flow, independently of its original name.
- The fifth transport argument at caller rsp+0x20 is a dword flag, not a string.

This resolves field roles; it does not recover any actual career URL/method value.
The existing URI hash-name candidate is consistent with the URL role, but a hash
match alone still is not an exact standalone name match.

Encoder dispatch 0x1cebbd0 compares 0x5d92c8f1 for its text/JSON path and
0xb6c95773 for its binary path. The latter calls 0x1d87100 at 0x1cebc28;
other selectors take error 0x67c6e0fb. The selected career service value remains
unobserved. Synthetic demo values must not be reported as recovered configuration.