# Ghidra session trace — October 5, 2026

## Completed

Ghidra 12.1.4 imported the installed executable into the ignored local project
`captures/ghidra-projects/NBA2K20Research`. The import and final database save succeeded.
The program is identified as Windows x86-64. No installed binary was edited.

The session URL is mapped at virtual address `0x142979470`, corresponding to the
previously documented file offset `0x2978870`. The import addresses below were obtained
from Ghidra's references to external WinHTTP symbols:

| Imported function | Import-table address |
| --- | --- |
| WinHttpSetOption | 0x142054860 |
| WinHttpOpenRequest | 0x142054870 |
| WinHttpAddRequestHeaders | 0x142054880 |
| WinHttpSendRequest | 0x142054888 |
| WinHttpReceiveResponse | 0x142054890 |
| WinHttpReadData | 0x142054898 |

These are import-table entries, not recovered call sites or application functions.

## Analysis limits

Automatic analysis reached the configured 300-second limit while disassembling entry
points. It reported a function-body/entry-point consistency error. The saved database
contains partial analysis; successful import/save does not mean code analysis completed.

The post-analysis script found no analyzed reference to the URL and no containing
application functions for the selected import references. Consequently it recovered
zero target function decompilations. A separate scan of executable sections found no
simple RIP-relative load of the URL, no absolute pointer to it, and no direct RIP-relative
call/jump to the five selected request/response import entries. Those scans are limited
patterns; absence of matches does not establish unused code, packing, or protection.

No HTTP method, request headers, body schema, session token format, certificate policy,
response fields, or WebSocket upgrade behavior has been established. Raw analysis
output, imported executable data, helper scripts, and database remain ignored locally.

## Next experiment

Use targeted analysis to establish executable-section boundaries and actual networking
call sites before interpreting decompiler output. If static references remain unresolved,
a bounded observation of the already-running game's WinHTTP calls may identify arguments
and call sites. That would require a separately documented runtime setup and experiment;
it was not performed here. Do not infer responses or alter certificate checks from
import names alone. No redirection or replacement server has been configured.
