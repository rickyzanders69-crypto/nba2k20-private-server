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
