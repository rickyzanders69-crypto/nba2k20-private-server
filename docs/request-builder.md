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

## Formatter follow-up

Non-pausing inspection followed RVA 0x1d90e60 into a loop over entries obtained
through RVA 0x1cec610. It extracts a count-like value from entry+4 bits 5..30,
uses the low five bits as a type selector (bounded by 0x13), and calls type-specific
accessors before writing formatted output. It calls RVA 0x1d917b0 for entry names.
Referenced literals include tab indentation and an opening array bracket.
This is code evidence of typed formatting, not recovery of the login fields.

The alternate output path at RVA 0x1d87100 computes an allocation size through
RVA 0x1d87b50, allocates, calls RVA 0x1d871d0, and returns output buffer/length.
Its wire representation remains unverified.

The next bounded runtime check will log only the selector passed into RVA 0x1cebbd0
and the previously observed send caller's total length, with thread IDs for correlation.
A selector event alone may belong to another request. No payload dumps or field values
are necessary to establish whether the login uses the JSON or alternate branch.

## Runtime-011 selector check

Two hardware breakpoints logged a format dispatch and a send caller, then cleared
breakpoints and detached automatically. Recorded events:

- Encoder selector 0xb6c95773, thread 0xe348.
- Observed send caller declared length 592, thread 0xc314.

The different thread IDs prevent direct same-thread correlation. This supports
execution of the alternate encoder somewhere in the running session, not a confirmed
login encoding. This check was triggered before a new explicit Connect instruction;
no exact user-click attribution is available. No request body or credentials were read.

The command syntax executed without the previous conditional error. However, the
subsequent process check again found no running game. Exit cause remains unknown;
repeat disappearance after debugger detachment is a stability concern, not proof
of anti-debugging behavior. The game was relaunched without attaching a debugger.
Further analysis should use non-pausing code reads until there is a specific reason
and a more reliable debugger lifecycle for another live experiment.

Further alternate-encoder inspection recovered a restricted scalar record layout.
See scalar-layout.md for instruction evidence and the synthetic fixture reader.
The alternate encoding remains uncorrelated with the login request.

Following security-session references now connects /login construction to the
alternate selector and identifier-based field insertions. See login-builder.md.
This is static code evidence; runtime-011 events remain uncorrelated.
