# Alternate encoder: restricted scalar fixture layout

Status: code-derived, partial, **not a verified NBA2K20 login wire format**.
Observed in the executable build/hash recorded in static-analysis.md through
non-pausing code inspection. No game request payload was captured.

## Confirmed instructions and interpretation

RVA 0x1d871d0 iterates collection entries, selecting branches with entry+4 low five
bits and repeating according to bits 5..30. In scalar branches it:

1. Loads the identifier at entry+0, byte-swaps it, and stores four bytes at output+0.
2. Stores a four-byte constant at output+4.
3. Gets a scalar through a type-specific accessor, extends it, byte-swaps the qword,
   and stores eight bytes at output+8.
4. Advances output by 16 at RVA 0x1d87a76.

| Restricted branch | Constant stored on little-endian CPU | Marker interpreted big-endian |
| --- | --- | --- |
| Zero-extension branches | 0x89509e3d | 0x3d9e5089 |
| Sign-extension branches | 0x3b2c1339 | 0x39132c3b |

Thus the restricted records are: big-endian identifier (4 bytes), marker (4),
scalar (8). The labels unsigned-like and signed-like describe extension behavior;
they are not recovered original schema type names. Other branches exist, including
variable-length and compound data, and are deliberately unsupported by the fixture tool.

At RVA 0x1d87ad0 the encoder writes a 16-byte zero terminator. The size routine
RVA 0x1d87b50 counts 16 bytes per item plus additional payloads rounded to eight-byte
boundaries. The 592-byte runtime request must not be assumed to contain 36 scalar
fields merely because 592 is divisible by 16; format and extra payloads are unknown.
Jump-table data after the encoder return was excluded from code interpretation.

## Synthetic fixture validation

`tools/scripts/scalar_fixture.py` reads only the restricted scalar layout and
returns offsets, identifier hex strings and kind labels. It deliberately excludes
values and rejects unknown markers, truncation, missing/nonfinal terminators, and
inputs over one MiB. It does not read game memory, communicate with a server,
write files, or restore any game mode.

`tests/test_scalar_fixture.py` supplies synthetic records with identifiers 0x01020304
and 0, unsigned value 42 and signed value -2. None of these are game-derived fields.
Tests cover byte order, value exclusion, empty collections, and malformed/unsupported
inputs. A passing test confirms the restricted fixture behavior, not interoperability.

## Remaining gate

Correlate the login request with a particular encoding and map its actual field
identifiers through upstream construction. Then validate an authorized local sample
against code evidence. Response status, authentication, save data, and gameplay
services remain separate unknowns; no success response should be invented.
