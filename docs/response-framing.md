# Response framing and offline fixture inspector

Status: partial, code-derived binary container inspection. No successful login
response has been captured or accepted by the game. Raw code output stays ignored.

## Compression-front-end correction

The earlier generic input-parser lead at RVA 0x1d4c6a0 is a compression/input front
end, not the binary record parser. Inspected code recognizes 1f 8b, checks compression
method 8, handles gzip header flags and configures an inflate-like path.
The wrapper RVA 0x1d86840 attempts mode-3 decoding; when its output length matches
and is nonzero, it uses the expanded bytes. Otherwise it keeps the original input.
The actual binary record parser called afterward is RVA 0x1d86990.
This is support for gzip-wrapped input, not proof that every login response is gzip.
The separate JSON route remains available.

## Record table and payload area

RVA 0x1d86990 scans field identifiers at 16-byte intervals, byte-swapping each,
until the identifier is zero. It places the payload base immediately after that
16-byte terminator (RVAs 0x1d869cd..0x1d869fb). It then reads each record:

| Record bytes | Meaning established by code |
| --- | --- |
| 0..3 | Big-endian field identifier; zero terminates table |
| 4..7 | Big-endian type marker |
| 8..15 | Inline scalar or two big-endian payload-reference operands |

Reference offsets are relative to the payload area, not to each record. Repeated
identifiers accumulate elements in the internal collection; a dictionary that
silently overwrites duplicates would lose data. The record loop is at 0x1d870b2.

## Reviewed markers

| Marker | Observed operation | Inspector label |
| --- | --- | --- |
| 3d9e5089 | Byte-swap qword; setter 0x1cf1140 | unsigned-qword |
| 39132c3b | Byte-swap qword; setter 0x1cf0fa0 | signed-qword |
| 1423add2 | Byte-swap dword; setter 0x1ceed90 | identifier-dword |
| 6314db26 | Byte-swap dword and test nonzero; setter 0x1cf12e0 | boolean-dword |
| b7ea1cd0 | Rearrange float's four bytes; setter 0x1cef8e0 | float-dword |
| 320b919b | Swap dword and two words independently; setter 0x1cf0e00 | network-address |
| 36182e83 | Offset and byte count; setter 0x1cf0400 | bytes |
| 6e46752f | Offset and byte count, bounded zero search; setter 0x1cefa70 | narrow-string |
| 7a4d534c | Offset and character count, swapped 16-bit units; setter 0x1cf05a0 | wide-string |

Additional compound and numeric markers exist and are deliberately unsupported by
the offline inspector. Blob contents may themselves encode another container; the
inspector reports their locations/lengths rather than recursively interpreting them.

The network-address branch at 1D86A8F..1D86AC1 reads the inline eight-byte
value as big-endian 32/16/16-bit components, not one big-endian qword. The setter
requires internal type 0F. The offline codec in network_address_fixture.py keeps
the components separate and does not infer the meaning of either 16-bit word.
Repeated records accumulate address-array elements. Four synthetic cases were
checked against this copied decoder branch in an independent Unicorn emulator;
no game calls or writes were made. This establishes byte order, not live endpoint
connectivity. The inspector reports only the type and never address values.

## Tool limits versus game behavior

`tools/scripts/response_fixture.py` inspects a supplied synthetic byte buffer and
returns wrapper, decoded size, table/payload boundary, IDs, markers, kinds, and
payload offsets/lengths. It never returns values, writes a file, reads game memory,
or communicates with a server. No external Python packages are required.

The tool deliberately enforces stricter policies than the observed game code:

- One MiB limits on both input and expanded bytes.
- Single complete gzip member with valid checksum; rejects concatenation/trailing data.
- Full zero-filled terminator, not merely a zero identifier.
- Reject unknown markers and all negative/out-of-range references.
- Count wide-string payload sizes in bytes safely (two per character).
- Require bounded string terminators; reject orphan payload in inline-only fixtures.

These checks are research-tool policy, not assertions that the game rejects the
same inputs. Unlike the earlier outbound scalar fixture helper, this inspector
treats any zero identifier as termination. A zero-ID scalar is not a response field.

## Validation and limits

Synthetic tests cover raw/gzip equivalence, payload base across multiple records,
wide-character widths, preservation of repeated identifiers, unsupported/truncated
records, reference bounds, missing string terminators, gzip checksum/truncation,
multiple members, and expansion limits. All 13 repository tests passed.
No real account data or server response is used in these tests. Passing them verifies
our limited inspector, not a login handshake or game compatibility.

Next: inspect unsupported nested record types and how decoded configuration becomes
service initialization. Authentication and downstream gameplay data remain unknown;
a guessed SUCCESS/key response is not a working MyCAREER implementation.

## Synthetic service arrays

The service-array validator builds on this inspector's supported repeated records.
See [service-array-fixtures.md](service-array-fixtures.md) for its restricted shape,
code evidence, and limits. The expanded suite has 19 passing tests; no game
interoperability is established.
