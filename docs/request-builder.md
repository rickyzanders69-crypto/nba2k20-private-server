# Request-buffer construction path — October 5, 2026

## Evidence and method

Following the runtime-010 parent vtable (RVA 0x2b99f30), read-only inspection of code
in a fresh, responding game process found a path that assigns the first segment's
buffer and length. This inspection used ReadProcessMemory and Capstone 5.0.9,
installed only under ignored captures/python-tools. It did not attach a debugger,
set breakpoints, suspend threads, invoke game methods, or write process memory.
Only code, selected image table entries, and referenced constant strings were read;
no request instance, payload, credential, or token was read. Raw output remains local.

Capstone installation/API references:
https://www.capstone-engine.org/download.html
https://www.capstone-engine.org/lang_python.html

## Corroborated code path

The parent object's vtable slot 0x68 points to RVA 0x1f06c30. That routine calls
RVA 0x1f06ca0, whose continuation contains these assignments:

| Instruction RVA | Observed effect |
| --- | --- |
| 0x1f07005 | Calls RVA 0x1cebbd0 with output locations for buffer and length |
| 0x1f07069 | Stores output buffer into parent+0x108 |
| 0x1f0707e | Stores output length into parent+0x110 |
| 0x1f07088 | Stores another selected value into parent+0x118 |

The embedded stream starts at parent+0xf8, so parent+0x108 and +0x110 correspond
to the stream's first-buffer pointer (+0x10) and first length (+0x18).
This provides a direct code path for populating the fields seen in runtime-010.
It does not establish that this exact branch ran for the user's login attempt.

The path obtains a format-like value through collection lookup key 0x8bbc3f05.
It selects a constant string based on comparison with 0x5d92c8f1:

- Equal: application/json; charset=UTF-8
- Other: application/octet-stream

Those are referenced program literals, not captured outbound headers.
RVA 0x1cebbd0 also dispatches on 0x5d92c8f1 and 0xb6c95773; an unsupported value
returns another status. The second branch calls RVA 0x1d87100. The first branch
constructs a temporary output stream, calls RVA 0x1d90e60, obtains a buffer,
and writes buffer/length through the passed output locations.

## Analysis limits

- Calling this a format dispatch is an interpretation supported by the adjacent
  MIME selection; the integer identifiers' original names are unknown.
- JSON support exists in this path. The login format has **not** been verified.
- Request field names, values, authentication, compression/encryption and response
  parsing remain unknown. No compatible server implementation follows from this alone.
- x64 exception directory entries supplied bounds for initial inspection, but several
  routines are split into continuation regions. Inspection was extended only to
  explicit nearby branch destinations; no claim of complete function recovery is made.
- The parent vtable scan uses the initial 14 function pointers only. Adjacent data
  must not be treated as more vtable slots.

## Next targets

Follow the formatter at RVA 0x1d90e60 and alternate encoder at RVA 0x1d87100 through
read-only code inspection. Corroborate the login's format selection before constructing
fixtures. Prefer this non-pausing method after the runtime-010 debugger failure.
