# Login service configuration consumer — October 5, 2026

Status: code-derived routing/configuration path, not a working server or recovered
player profile. RVAs apply to the executable hash in static-analysis.md. Inspection
read code and image constants without invoking methods or reading live payload values.

## Direct response-to-consumer link

Security-session UpdateRequest looks up blob field 0xb5017d25 at 0x1f178f7,
obtains its first item's buffer/length, then calls the mode-3 binary decoder at
0x1f17952. On successful decoding, it passes the collection to 0x1ef6c00 at
0x1f17976. The receiver is session+0x130.

Routine 0x1ef6c00 looks up field 0xc493acfe through 0x1ced210 at 0x1ef6cbe,
extracts a count from header bits 5..30, and iterates dword elements through
0x1cea9f0. It also calls 0x1ef7750, whose reviewed opening references the literal
`DEBUG:vcservicelist.json` at image RVA 0x2b9a280. This is a debug-path candidate,
not proof that the file exists, is enabled, or overrides production routing.
No such file was created.

Elements are passed through routine 0x1ef6960, which contains the exact diagnostic
literal `VCONLINE_SERVICE_MANAGER::AddServiceConfiguration` (image RVA 0x2b9a2e0).
This corroborates a service-configuration interpretation of the decoded data.
CRC-32 of SERVICES is 0xb5017d25, but the selected image-literal scan did not find
an exact standalone matching name. SERVICES remains a candidate name, distinct
from the confirmed consumer behavior.

## Service entry handling

0x1ef6960 allocates/constructs an entry and copies the indexed collection item via
0x1cee550 at 0x1ef6a4c. It calls 0x1ef7560 to process its configuration, then reads
identifier 0xc493acfe via 0x1ced060 at 0x1ef6a9c into entry+0x40. Zero selects
error 0x1957541c at 0x1ef6aab. A successful entry is inserted into a managed list;
a matching existing identifier is checked first at 0x1ef6b10.

The numeric element identifier and service entry key use the same field identifier
0xc493acfe in different contexts. Its original name remains unknown. Copying a
synthetic scalar with that identifier is not sufficient to reproduce this schema.

## Reviewed configuration processing

The entry processor 0x1ef7560 initializes members and consumes these identifiers:

| Identifier | Call RVA | Observed behavior |
| --- | --- | --- |
| 0xf01f7ff7 | 0x1ef75bc | Optional lookup; first-byte accessor sets entry+0x48; a nonzero value skips subsequent processing |
| 0x1d49e566 | 0x1ef7603 | Float-returning accessor; stored at entry+0x4c |
| 0x8d3af58c | 0x1ef7619 | Float-returning accessor; stored at entry+0x50; values are reordered when the first exceeds the second |
| 0xf7fc0f73 | 0x1ef7661 | Integer-returning accessor; paired with the next float |
| 0x886c2b7b | 0x1ef7675 | Float-returning accessor; positive integer/float pair creates an entry in an internal array |
| 0xe7653335 | 0x1ef7689 | Second integer-returning accessor |
| 0x0120afe6 | 0x1ef769d | Second float-returning accessor; same positive-pair handling |

These observations do not establish endpoint names, units, retry semantics or all
required fields. No exact standalone image-literal matches were found for these
identifiers in the selected scan. Do not infer their names from numeric patterns.

The login consumer records failures from this path and can continue after diagnostic
handling, as described in nested-login-data.md. Therefore a successful top-level
login result does not prove a populated usable service manager.

## Profile/career boundary and next gate

This branch installs service configuration; no reviewed operation here loads a
MyPLAYER profile, career save or progression record. The next useful trace is the
service manager's lookup/request dispatch from profile/career callers, together
with complete nested service record framing. That should identify the concrete
follow-up endpoint and response consumer. Until then, neither a profile schema nor
a live-compatible login response is established. No game file, cache or save changed.

## Indexed field arrays — confirmed copy behavior

Reviewed the full 0x1cee550 copy routine through its return at 0x1cee9d8.
It loops over source fields, dispatches on the low five type bits of field+4,
and reads the supplied service index (r12d) from each field. Destination setters
receive index zero. Thus AddServiceConfiguration builds a single service record
from parallel indexed fields, rather than requiring a recursively nested object
for every service. Qword copy uses 0x1cea9c0 -> 0x1cf1140 at 0x1cee6f0/70a;
identifier copy uses 0x1cea9f0 -> 0x1ceed90 at 0x1cee821/83b; string branches
use 0x1d7a310 -> 0x1cefa70 or 0x1cefc10. Blob copy separately obtains the
selected item's length and pointer before calling 0x1cf0400.

This is an internal representation finding. The supported scalar fixture encoder
and partial response inspector do not yet implement all these array wire markers.
Missing-index behavior, required equal lengths, and malformed-array acceptance
have not been established.

## Built-in local configuration loader

The complete 0x1ef7750 routine contains the exact diagnostic name
`VCONLINE_SERVICE_MANAGER::LoadLocalServiceConfigurations` at RVA 0x2b9a2a0.
It checks manager prerequisites, calls 0x1cde490 with `DEBUG:vcservicelist.json`
at 0x1ef77ed, requires SUCCESS, then passes the returned buffer to the previously
reviewed text parser 0x1cf56c0 at 0x1ef785d. It iterates 32-byte parsed nodes and
requires these five field identifiers through 0x1cf4580:

| Field identifier | Lookup RVA | Destination handling |
| --- | --- | --- |
| 0xc493acfe | 0x1ef790c | Identifier setter 0x1ceed90 at 0x1ef79b0 |
| 0x12bbf3ab | 0x1ef7929 | String setter 0x1cefa70 at 0x1ef7a2e |
| 0x0ef32000 | 0x1ef7945 | Identifier setter 0x1ceed90 at 0x1ef79d6 |
| 0xa78a16c7 | 0x1ef7961 | String setter 0x1cefa70 at 0x1ef79ef |
| 0x8bbc3f05 | 0x1ef797d | Identifier setter 0x1ceed90 at 0x1ef7a15 |

Each setter uses the parsed node index. Missing required nodes take diagnostic
cleanup paths; successful conversion returns the collection at 0x1ef7c14.
The string and format identifiers match request setup in mycareer-remote-read.md.
Original field names and numeric conversion semantics remain unresolved.

The DEBUG virtual mount's physical location and activation during this runtime
have not been verified. This is code evidence for a local loader, not evidence
that placing a JSON file beside the executable enables an override. No such file
was created and no loader was invoked. Next: trace virtual-file resolution and
the loader's caller handling before attempting any project-only configuration test.

Activation and physical backing are now traced in [local-service-routing.md](local-service-routing.md).
The DEBUG alias targets TMP, whose backing is the user's Steam-local TMP.BIN
container. Presence of vcservicelist.json inside it remains unverified.
