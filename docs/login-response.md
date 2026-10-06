# Login-response checks — October 5, 2026

Status: code-derived response processing, **no successful server exchange captured**.
Inspection used read-only code reads from the responding game; no debugger attached,
threads suspended, methods invoked, code patched, or credential values read.
Addresses are RVAs for the executable hash in static-analysis.md.

## Transport and decoding

Parent completion routine RVA 0x1f078a0 examines response state and decodes structured
content according to a selected format:

| Selector | Wrapper | Decoder target | Observed behavior |
| --- | --- | --- | --- |
| 0xb6c95773 | 0x1cebb10 | 0x1d86840 | Called with mode 3; attempts compression decoding before binary records |
| 0x5d92c8f1 | 0x1cebb40 | 0x1d87e50 | Skips leading material, requires opening byte 0x7b (`{`), then loops over entries |

The second behavior corroborates its JSON role. The first wrapper attempts compression decoding through
RVA 0x1d4d0f0 to 0x1d4cd50 and a compression/input front end at 0x1d4c6a0, then invokes binary parser 0x1d86990. Its complete
binary response grammar has not been recovered. The outbound restricted scalar
fixture reader is not a complete response decoder.

RVAs 0x1f07c93..0x1f07ca5 distinguish the numeric range 200..299 from other nonzero
transport status values. This is consistent with an HTTP status check; the origin
of that stored status needs further callsite tracing. The completion routine also
checks several internal result codes and flags. An HTTP 200 response alone is not
established as sufficient for a valid login.

## Security-session checks

UpdateRequest begins at RVA 0x1f17500. It first checks the pending request state
through RVA 0x1f068e0. After completion, it accesses a decoded collection in the
pending request at +0x40. Reviewed checks include:

| Check | Instruction/call RVA | Evidence and limit |
| --- | --- | --- |
| Result identifier 0xe3920695 | 0x1f1770d | Compared with 0x504521a8 at 0x1f17719; other values branch into error handling |
| Session key identifier 0xda780e45 | 0x1f17779 | Returned value saved, tested nonzero at 0x1f17785; zero follows error path 0x6513ad58 |
| Additional key 0x329a965f | 0x1f177ab/0x1f177c8 | Conditional time-like arithmetic/update; original field name unknown |
| Additional key 0x2449647e | 0x1f17830/0x1f17854 | Conditional update through another subsystem; semantics unknown |
| Additional key 0x93f13b2d | 0x1f17873 | If present, reads a qword and stores it into session+0x1218 |
| Additional key 0xb20c17e8 | 0x1f178e3 | Reads a qword into session+0x11d0 |
| Structured key 0xb5017d25 | 0x1f178f7 | Parses associated data through mode-3 decoder |
| Structured key 0x7f907735 | 0x1f17f13 | Checks internal type 0x12, iterates items and parses/merges them |
| Structured key 0x16380395 | 0x1f18078 | Iterates associated payloads through another deserialization path |

These are not a complete required-field list. Conditional code does not prove every
field is optional in every game state. Other service initialization and downstream
checks remain uninspected.

## Names and types

- 0x504521a8 matches CRC-32 of the program literal SUCCESS (for example RVA 0x2ac4bc8).
- 0xda780e45 matches CRC-32 of SESSION_KEY, found as a program literal at RVA 0x2b9ea08.
- RESULT computes to 0xe3920695, but was not found as an exact matching literal in
  the selected .rdata scan. It remains a candidate name for the confirmed result check.

The session-key getter RVA 0x1ced400 requires internal type 6 before calling the
qword accessor. Missing or wrong-type entries return zero. Thus a nonempty string
named SESSION_KEY is not equivalent to the observed type-6 nonzero value.
The result getter RVA 0x1ced060 supports internal types 0x0c, 0x10 and 0x11 via
numeric/hash-name access paths. This is internal container behavior, not a recovered
wire type mapping for all those forms.

The nonzero test does not establish whether a session key is authenticated,
server-issued, encrypted, or accepted by later services. Do not invent a key or
report online status from a guessed SUCCESS response.

## Next gate

Recover the binary input parser's framing/type mapping and inspect downstream
service initialization. Then validate locally against code-derived fixtures and a
correlated sample if available. No hosts, TLS settings, original files or saves
need to change for this research. MyCAREER and MyPARK remain unavailable.


Follow-up framing, gzip support and reviewed type markers are documented in
response-framing.md. A bounded metadata-only inspector is tested with synthetic buffers.

Nested payload consumers, cache effects and remaining completion gates are mapped in
[nested-login-data.md](nested-login-data.md).

The direct nested response-to-service-manager path is mapped in
[login-service-consumer.md](login-service-consumer.md). This branch is service
configuration, not an established profile/career payload.

The traced result/session/service subset is now covered by a restricted synthetic
nested inspector. See [login-subset-fixtures.md](login-subset-fixtures.md). It is
not a complete required-field schema and has not been accepted by the game.
