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

## Construction-lead correction — runtime-007/008/009

The nearby routine at RVA 0x1f06a40 is **not established as a login constructor**.
Following its accessor at RVA 0x1d7d870 showed a lookup of the literal
`Content-Length` in an associated collection, followed by numeric conversion.
Consequently its returned value cannot be treated as a body-buffer address.
This rejects the earlier construction interpretation; the actual two-part reader
and size method remain corroborated independently.

That routine also writes a 32-bit value at stream+0x1c, overlapping the upper half
of the qword interpreted as length at +0x18. This reinforces the need to distinguish
stream roles and instances before applying its layout to login.
The helper at RVA 0x1f078a0 contains cached status handling and collection lookups;
its serialization role is not established.

A read-only scan of executable sections in the running process found two RIP-relative
references to the observed stream vtable: RVAs 0x1ef5fe3 and 0x1ef6172.
Instruction inspection at those references showed the vtable stored into parent+0xf8,
with parent stored at subobject+0x08 and adjacent fields zeroed. This establishes
embedded-stream initialization sites, not login body serialization or field names.
Only executable sections were scanned; no process-memory file was saved.
Some earlier disassembly started within an instruction; those prefix instructions
are excluded from interpretation. The aligned vtable-reference instructions are used.

Next experiment: at the already observed network caller, verify the stream vtable
and record the two lengths and nested-stream method addresses. Do not dump the body
or assume this shared stream class alone identifies the login builder.
CDB detached after all three inspections; the game was verified responding.

## Login segment values — runtime-010

After the user reported pressing Connect, the hardware breakpoint at the previously
observed send call (RVA 0x1d97541) was hit. Selected arguments/fields recorded:

| Value | Observation |
| --- | --- |
| Declared total | 592 bytes |
| First segment length (+0x18) | 592 bytes |
| Second segment length (+0x20) | 0 bytes |
| Position (+0x28) | 0 |
| Stream vtable RVA | 0x2b99d28 |
| Parent vtable RVA | 0x2b99f30 |
| Reader RVA | 0x1f06920 |

This instance's total equals the first segment length; no second-segment bytes are
required for this observed request. The parent vtable gives another code-reference
lead for locating where the first buffer is assigned. None of these observations
identifies serialization, field names, authentication, or a compatible response.
This callsite is associated with the earlier login observation; the URL was not
independently reread in this experiment. No body bytes were captured or sent by
the debugger, and no stream method was invoked.

The breakpoint command's conditional expression used unsupported MASM `&&` syntax,
so execution paused at the caller rather than automatically logging and detaching.
The selected readings were recovered interactively, all breakpoints cleared, and
qd detached. The subsequent process check found no running NBA2K20 process; the exit cause is unverified. This was
an instrumentation error; it provides no evidence about a game/server failure.
Future breakpoint commands must use nested conditions or an explicitly selected
expression evaluator, with syntax checked before describing them as automatic.

A subsequent non-pausing code inspection followed the runtime-010 parent vtable and
located buffer/length assignment and a format dispatch. See request-builder.md.
JSON support in that path does not establish the login's format or schema.
