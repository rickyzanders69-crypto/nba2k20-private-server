# Security-session login builder

Status: code evidence from this executable build, not a successful server exchange.
All inspection was non-pausing and read-only; no instance values were read.

## Request and encoding connection

A diagnostic literal identifies the routine beginning at RVA 0x1f16590 as
VCONLINE_SECURITY_SESSION::StartRequest. Its inspected continuations show:

- RVAs 0x1f168ed/0x1f168fc reference the UTF-16 literal /login (RVA 0x2b9f808).
- The alternate state references /update (RVA 0x2b9f818).
- RVA 0x1f169b1 references POST (RVA 0x264a1b0).
- RVA 0x1f169b8 passes 0xb6c95773 on the stack to the request-creation virtual call
  at RVA 0x1f169ee. This is the selector routed to the alternate encoder in the
  previously inspected serializer.
- The routine adds identifier-based fields into request+8, then invokes request
  vtable slot 0x68 at RVA 0x1f16d55, consistent with the inspected parent setup path.

This provides a stronger static connection between /login and the alternate binary
encoding. It does not replace a correlated runtime capture: the virtual call's target
and specific instance have not been independently followed end to end.

## Field insertion sites

Offsets below are code operands relative to the security-session object unless
otherwise stated; no values at these addresses were collected.

| Identifier | Insertion call RVA | Source in code | Name evidence |
| --- | --- | --- | --- |
| 01caaee8 | 1f16a48 | qword +1c0 | USERID: exact CRC match to program literal |
| 3e6d9a3b | 1f16a6d | argument saved on stack | USERNAME: exact CRC match to program literal |
| 12e8edf9 | 1f16a92 | dword +1224 | LANGUAGE: calculated candidate only |
| 80592dd9 | 1f16abe | dword +ec in referenced object at +150 | VERSION: exact CRC match to program literal |
| cff900a4 | 1f16ae3 | dword +1228 | SKUID: calculated candidate only |
| 109264e0 | 1f16b08 | qword +1200 | Unknown |
| 517c7ed8 | 1f16b2b | configuration lookup result | Unknown |
| b20c17e8 | 1f16b50 | qword +11d0 | Unknown |
| 63b8213b | 1f16b84 | non-null pointer +1208 | Unknown; conditional |
| c7ce9f1c | 1f16bb8 | non-null pointer +1210 | Unknown; conditional |
| 93f13b2d | 1f16bf8 | qword +1218 | Unknown |

There is also a collection merge at RVA 0x1f16bd3 when an associated collection is
present. The table is not an exhaustive wire schema and insertion order must not be
assumed to be transmission order. Helpers differ by field type; qword sources alone
do not establish whether the original value is an integer, string, or object pointer.

## Identifier-name evidence

The fallback name identifier routine RVA 0x1d375f0 starts with all ones, calls
RVA 0x1d38290 and complements the result. The latter uses a byte-indexed reflected
CRC update; its constant table at RVA 0x2ac5240 starts 0, 77073096, ee0e612c, 990951ba.
Selected checks agree with Python zlib.crc32. Only this fallback path is identified;
the routine also has a lookup/cache path.

Scanning printable strings in .rdata and hashing them yielded exact matches:
USERID (literal RVA 0x2979e54), USERNAME (0x297f0c8), VERSION (0x20b4918).
CRC equality is name evidence, not proof of original developer naming or field meaning;
collisions are possible. LANGUAGE and SKUID were candidate calculations and not
matching literals found in that scan. Do not promote them to confirmed names.

## Telemetry distinction

The literal LOGIN at RVA 0x2b9fa68 is referenced in UpdateRequest near VCTELEMETRY,
TYPE, EVENT, NAME and VERSION. That code adds skuid and session_key to an event-like
object. It must not be used to assert those lowercase names are login wire fields.
No session key, user ID, username, token, or password value was read or published.

## Remaining work

Validate the request-creation virtual target and format propagation; map remaining
identifier names and exact types; obtain a correlated authorized local sample if
needed. Server responses and authentication validation remain unknown. MyCAREER
and MyPARK are not restored by these findings.

Response completion and security-session acceptance checks are now mapped in
login-response.md. These are code-derived checks, not a complete server contract.
