# Nested login data — October 5, 2026

Status: read-only code evidence for the executable identified in static-analysis.md.
No successful response, nested payload contents, or restored gameplay was observed.
Inspection read code and image constants without pausing the game, attaching a
 debugger, invoking game functions, or reading account/session values.

## Nested collection and cache path

UpdateRequest's field 0x7f907735 is processed as internal type 0x12, iterated,
decoded and aggregated before the call at RVA 0x1f18024 to 0x1d9d000.
That target locks its receiving object, calls 0x1d9cc50, and branches on whether
the supplied collection exists and has a positive count at +0x18.

| Branch | Code evidence | Interpretation and limit |
| --- | --- | --- |
| Nonempty collection | 0x1d9d06a calls 0x1cebb70; successful nonempty output is passed at 0x1d9d0a5 to 0x1ce0a80 with the literal `PLS:fc.bin` | Serialization followed by a file-service save path; not an observed disk write |
| Missing/empty collection | 0x1d9d0ee calls 0x1cdd190 with the same literal | File-service delete path; not an observed deletion |
| Save helper | 0x1ce0a80 delegates to 0x1ce0ac0, which references `VCFILE::Save` at 0x1ce0ba5 | Corroborates save semantics; physical path and complete routing remain unknown |
| Delete helper | 0x1cdd190 delegates to 0x1cdd1b0, which references `VCFILE::Delete` at 0x1cdd2b3 | Corroborates delete semantics; return behavior depends on file-service state |

`PLS:fc.bin` is a program literal at RVA 0x2b19ef0, not a verified Windows
path. The name does not establish its contents, purpose, or relationship to career
saves. The branch means an empty guessed collection is not proven harmless.
Our inspection did not execute these methods or modify this cache.

## Separate payload loader

Field 0x16380395 leads to the call at 0x1f18147 to 0x1cf5d00.
This is distinct from the mode-3 binary record decoder used elsewhere:

- 0x1cf5d54 recognizes an opening `{`; a small character classification branch
  also accepts selected leading bytes. These paths continue to 0x1cf5840.
- 0x1cf5d77 checks the ZIP local-header signature 0x04034b50.
- 0x1cf5d92 checks gzip magic 0x8b1f; header extraction calls 0x1d88ed0.
- 0x1cf5d98..0x1cf5dcc checks a two-byte header divisible by 31, no preset-dictionary
  flag, and method 8, consistent with a zlib framing branch. It calls 0x1d4e330.
- After successful preprocessing, 0x1cf5f1f invokes 0x1cf5840 using either the
  original input or a temporary decoded buffer.

These branches do not establish a complete ZIP/gzip/zlib grammar, accepted JSON
schema, or validated bounds. The final loader and its output remain unresolved.
The existing response_fixture.py inspector covers the outer reviewed raw/gzip
binary records only; it must not recursively apply that grammar to this field.

## Completion is a separate gate

Near the end of UpdateRequest, the code calls 0x1cf2ef0 at 0x1f182e3,
updates session members +0x1b0/+0x1b8 under a lock, destroys the pending request
through a virtual call, clears session+0x168, then writes SUCCESS at 0x1f18330.
This describes the reviewed completion path, not proof that later career/profile
services accept the resulting state. Its cache operations are mapped in the follow-up below; its consumer role remains unresolved.

## Next work

Continue from the parser and setup findings below, identify the nested schemas and physical cache
routing, then design an isolated fixture experiment with a separate test profile
and a documented rollback. Do not send invented nested data to the original game
profile. MyCAREER and MyPARK remain unimplemented.

## Follow-up: text parser and final cache setup

Read-only inspection followed 0x1cf5840 through its token reader 0x1cf5070.
The token reader checks double quotes and colon-separated names (0x1cf5102,
0x1cf517a), handles escaped string characters (0x1cf5134..0x1cf5149), and
references the exact literals `true`, `false`, and `null` at 0x1cf52af,
0x1cf52f2, and 0x1cf532e. Opening/closing object and array characters adjust
nesting state (0x1cf5357..0x1cf537b, 0x1cf546e..0x1cf54b2).
This establishes a JSON-like text parser, not its exact conformance or the
application's required property names. The outer structured field identifiers
must not be confused with this parser's separate node representation.

The loader uses 32-byte child slots (for example 0x1cf5a60..0x1cf5a6a) and
checks nesting state against 0x40 at 0x1cf5bf2. These are implementation observations,
not permissions to feed malformed or deeply nested input to the game. Full parse
termination, duplicate-name behavior, and schema validation remain unresolved.

The final call to 0x1cf2ef0 now has a reviewed continuation through its return
at 0x1cf3094:

| RVA | Observed operation | Limit |
| --- | --- | --- |
| 0x1cf2f38 | Locks object+0x28 | Object role still unidentified |
| 0x1cf2f41 | Frees prior buffer at object+0x38 | Not a career-save operation established by evidence |
| 0x1cf2f6a | Calls the reviewed delete helper with `cf.bin` and selector 0xc453733f when object+0 is nonzero | Physical destination and selector name unknown |
| 0x1cf2fc3 | Passes supplied text to 0x1cf56c0 | Wrapper/schema behavior requires further tracing |
| 0x1cf3003 | Calls the save helper with `cf.bin`, supplied text and length on the populated-node branch | No actual file write observed |
| 0x1cf3022 | Allocates/copies text through 0x1ce3c40 and stores returned pointer at object+0x38 | No text contents read |
| 0x1cf3060 | Calls 0x1cf1860 when object+0x58 is not positive | Consumer/service semantics remain unresolved |

`cf.bin` is a distinct literal at RVA 0x2ac4b2c. It must not be equated with
`PLS:fc.bin` or a Windows path without routing evidence.

UpdateRequest does not inspect the result returned by 0x1cf2ef0 between the call
at 0x1f182e3 and its final SUCCESS write at 0x1f18330. Similarly, the separate
payload-loader error at 0x1f18154 leads through conditional diagnostics and then
continues its loop; it is not an immediate login failure in the reviewed branch.
Consequently a reported login SUCCESS is not evidence that every nested payload
loaded successfully or that the cache/service initialization completed.

The next concrete inspection targets are 0x1cf56c0, 0x1cf1860 and the file-service
routing for selector 0xc453733f. A local experiment must check downstream consumers
and cache outcomes as well as login status. No guessed response is ready for a
live game test yet.

## Follow-up: configuration lookup and invalidation

The wrapper 0x1cf56c0 initializes parser state, allocates a temporary 32-byte node,
calls 0x1cf5840 at 0x1cf57e6, and only transfers the parsed node into its destination
via 0x1cf4bf0 when the parser result is SUCCESS. It then clears/frees the temporary
node. This links the final cache setup to the reviewed text parser; it does not
recover a valid configuration schema.

Three closely matching accessor routines consume separate buffers:

| Accessor RVA | Buffer member | Lookup evidence |
| --- | --- | --- |
| 0x1cf27b0 | object+0x38 | Calls text parser wrapper, iterates 32-byte child nodes, compares node+0x10 with supplied nonzero identifier at 0x1cf2847 |
| 0x1cf2550 | object+0x40 | Same pattern, comparison at 0x1cf25e7 |
| 0x1cf26c0 | object+0x48 | Same pattern, comparison at 0x1cf2757 |

On a match these routines copy the node to the caller's destination through
0x1cf3620 and return the program literal SUCCESS. Exhausting the parsed children
returns NOT_FOUND. A missing receiver, zero identifier or missing buffer returns
zero. These return forms are distinct from the numeric SUCCESS result used by
other routines. The semantic labels of the three buffers remain unknown.

The consumer 0x1cf1860 checks receiver+8 and then iterates pointers from receiver+0x30
using count receiver+0x50. For each nonzero entry it computes hash values via
0x1d375f0 for the entry name and values obtained through all three accessors:

| Hash comparison RVA | Stored entry member | Input |
| --- | --- | --- |
| 0x1cf1922 | entry+0x1c | entry name |
| 0x1cf19fb | entry+0x20 | formatted value from accessor 0x1cf27b0 |
| 0x1cf1ad8 | entry+0x24 | formatted value from accessor 0x1cf2550 |
| 0x1cf1bc7 | entry+0x28 | formatted value from accessor 0x1cf26c0 |

The accessors receive the identifier stored in entry+0x18. A changed comparison
causes cleanup of entry+8 and, when a dispatch object exists, the call at
0x1cf1c2a to 0x1d4b7f0 with event identifier 0xe0287d34 and that entry identifier.
An unchanged entry takes the branch at 0x1cf1bd8 and avoids this cleanup/dispatch.
This supports a configuration invalidation interpretation, but it does not establish
which services register these entries, what each value means, or whether an entry
is required for MyCAREER. No callback was invoked during inspection.

Next evidence gate: locate the registration/population sites for the entry table
and the consumers of event 0xe0287d34. Those sites can supply concrete property
identifiers and downstream behavior; guessing names from the cache filenames cannot.

Registration creation and selected exact names are now mapped in
[configuration-registrations.md](configuration-registrations.md). The session input
collection remains distinct from configuration until its source is traced.
