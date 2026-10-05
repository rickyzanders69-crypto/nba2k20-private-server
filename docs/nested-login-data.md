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
services accept the resulting state. The semantics of 0x1cf2ef0 are unresolved.

## Next work

Trace 0x1cf5840 and 0x1cf2ef0, identify the nested schemas and physical cache
routing, then design an isolated fixture experiment with a separate test profile
and a documented rollback. Do not send invented nested data to the original game
profile. MyCAREER and MyPARK remain unimplemented.
