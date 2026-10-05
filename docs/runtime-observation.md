# Bounded runtime networking observation

Purpose: observe the game's own WinHTTP request construction without modifying installed
files, responses, credentials, TLS policy, or routing. Debugging changes execution timing
and temporarily pauses the process. Runtime results must be recorded separately from
normal-run observations.

Tool: Microsoft's WinDbg package includes x64 CDB. Use hardware execution breakpoints
for exported WinHTTP entry points, avoiding software patches to their code bytes.
Observe hostname, port, method, path, request/body lengths, and caller locations first.
Do not publish raw headers, credentials, body dumps, or memory dumps. Logs remain ignored.

Attach with the detach-on-exit option `-pd`. End with `bc *` followed by `qd` so the
game remains running. If an attach attempt fails, report it and do not bypass game
protection or alter system security settings. Verify the game's process still runs
after detaching. The game may need a normal restart if the experiment interrupts it.

Relevant official documentation:
- https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger
- https://learn.microsoft.com/en-us/windows-hardware/drivers/debuggercmds/ba--break-on-access-
- https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/ending-a-debugging-session-in-cdb
- https://learn.microsoft.com/en-us/windows/win32/winhttp/winhttp-sessions-overview

An imported networking library does not establish use during CONNECT. If no breakpoint
is hit, the request flow remains unverified; alternative code paths require evidence.

## Runtime-002 results — October 5, 2026

WinDbg package 1.2606.22001.0 installed successfully. Its AMD64 CDB attached to the
game using `-pd`. Four hardware execution breakpoints were verified as enabled for
WinHttpConnect, WinHttpOpenRequest, WinHttpSendRequest, and WinHttpWriteData.
Each breakpoint logs selected arguments and executes `gc`; the initial command file
executes `g` so the game resumes. Windows reported the game as responding.

Two sequences were logged: one before the user was told the setup was ready and one
after the user reported clicking CONNECT. Exact click/call timestamps were not logged,
so this is temporal corroboration rather than a precise one-to-one event attribution.
Both sequences contained:

| Observed call | Selected arguments |
| --- | --- |
| WinHttpConnect | Host nba2k20-ws.2ksports.com; port 20217 |
| WinHttpOpenRequest | Method POST; path /Session/login |
| WinHttpSendRequest | Additional-header length 0; optional-body length 0; declared total length 592 bytes |

These are runtime API arguments, not proof that an HTTP request reached the service.
No WinHttpWriteData breakpoint hit was recorded. Headers added through other calls
were not inspected; additional-header length 0 does not prove absence of headers.
The body contents, serialization, authentication fields, response schema, and TLS
handshake remain unknown. The 592-byte length is specific to this observed attempt;
it is not a general fixed-size protocol requirement.

The raw log contains caller addresses for targeted follow-up and remains ignored.
No credential, body, or memory dump was captured. After observation, breakpoints were
cleared and `qd` detached the debugger. The game remained running and responding;
no CDB process remained. Installation files and certificate settings were unchanged.

Next: trace the recorded caller locations and where the body is constructed before
the failed network send. Do not substitute invented JSON or assume success responses.

## Body-stream trace — runtime-003/004

Read-only live disassembly of the recorded caller established the sequence around
WinHttpSendRequest. Before sending, the request wrapper calls the body object's vtable
slot 0x80 to obtain length, then calls WinHttpSendRequest with no inline body. The
success branch allocates a buffer, reads chunks through vtable slot 0x68, and calls
WinHttpWriteData. The failed-send branch does not pass through that chunk-writing loop.
This is code-flow interpretation, not proof that any body chunk was transferred.

After the user reported another CONNECT attempt, a hardware breakpoint recorded the
same 592-byte declared length and these stream method locations (relative to the game
module in this build):

| Vtable slot | Function RVA | Observed code behavior |
| --- | --- | --- |
| 0x80 | 0x1ef7550 | Returns sum of object qwords at offsets 0x18 and 0x20 |
| 0x88 | 0x1f2810 | Returns object qword at offset 0x28 |
| 0x90 | 0x1ef8280 | Stores the supplied value at offset 0x28 and returns 1 |

The vtable RVA was 0x2b99d28. Slot 0x68 is the next reader target; its implementation
was not inspected. Early script labels "state_method" and "next_method" were working
labels, not established semantics: getter/setter behavior above is more precise.
The slot-0x88 value appears position-like from its use but requires corroboration.
The two lengths' individual values and meanings were not recorded. These findings
do not identify JSON, binary framing, compression, encryption, or login fields.

Breakpoint clearing and qd were issued after the observation. A later follow-up could
not attach because NBA2K20.exe was no longer running; the logs do not establish the
exit cause. No subsequent runtime inspection occurred. No payload or credential dump
was captured, and raw code/log output remains ignored locally.

Runtime-006 subsequently inspected slot 0x68 in a fresh game session. See body-stream.md
for the two-part reader layout and construction leads. This adds code evidence, not
body contents or a verified login schema.

Runtime-007/008/009 followed the setup lead and located embedded-stream initialization
references. The nearby setup routine must not be treated as the login constructor:
its accessor looks up Content-Length and converts a numeric value. See body-stream.md
for the corrected interpretation. No request payload, token, or credential was dumped.
