# Login body-stream reader — October 5, 2026

Provenance: bounded read-only CDB inspection in runtime-006, using the vtable location
observed in runtime-004. All addresses below are relative to NBA2K20.exe for the build
and executable hash documented in static-analysis.md. Raw instruction output stays local.

## Reader behavior

Vtable slot 0x68 points to RVA 0x1f06920. Its observed instructions implement a
two-part read, bounded by requested length and current position:

| Object offset | Observed use | Interpretation limit |
| --- | --- | --- |
| 0x10 | Source address for the first region | Contents and ownership unverified |
| 0x18 | Length of the first region | No login-specific value recorded |
| 0x20 | Length of the remaining region | No login-specific value recorded |
| 0x28 | Current position; updated as bytes are read | Corroborates getter/setter interpretation |
| 0x08 | Parent/associated object pointer | Its type is not established |

When position is inside the first region, the reader copies from source+position,
advances the destination and position, and reduces the requested remaining length.
Once past that region it obtains a nested stream through the associated object's
offset 0x78 and calls that stream's vtable slot 0x78. It updates the position and
reported read count. No serializer or encryption operation was identified in this
reader. Absence here does not exclude those operations upstream.

This supports the previous size method's sum of lengths at offsets 0x18 and 0x20.
It does not establish what either segment represents in the network protocol.

## Construction lead

A nearby routine at RVA 0x1f06a40 calls RVA 0x1d7d870 with a request-like object,
stores the returned address into the stream's offset 0x10, and copies a 32-bit length
from the passed object's offset 0xe4 into offset 0x18. It also calls RVA 0x1f078a0.
These are leads for construction analysis; applicability to the particular login
instance needs runtime or reference corroboration.

A separate arbitrary nearby disassembly location was also tried, but it was not a
verified function boundary; no conclusions are based on that output.

## Still unknown

- The two segment lengths for the observed 592-byte login request.
- Segment contents, field names, framing, compression, or encryption.
- Authentication fields and expected server response.
- Whether all login requests share this stream implementation and length.

The next targeted inspection should follow the construction lead and record segment
lengths/classification for a real login without publishing values or credentials.
No stream method was invoked by the debugger, no body bytes were dumped, and no code
or transport result was modified. The short command script ended with qd.
