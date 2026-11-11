# Inventory and progress — October 5, 2026

## November 11, 2026 checkpoint

- [MyPLAYER progression](full-player-potential.md) records the shared build
  tuning, attribute and badge support, and the live save/reload results.
- [Neighborhood stores](neighborhood-stores.md) records catalog, artwork,
  checkout and persistence work for apparel, shoes, tattoos and rides.
- The outdoor Buy Boost stand now completes checkout in the PC client. The
  server-side tests cover all twelve products in a mixed cart and stock
  persistence. Client reload and game consumption are still pending.
- The local suite passed 301 tests. This checkpoint covers the loopback
  environment. Community multiplayer remains unverified.

The [October 25 checkpoint](checkpoint-2026-10-25.md) and the sections below
record earlier milestones.

## Confirmed from the local project

- Existing Git repository, branch `research/network-capture`, baseline commit `8f52741`.
- Working tree was clean before this continuation; no remote was configured.
- README, ignore rules, four research documents, capture README, and empty component folders existed.
- No server implementation, packet capture, endpoint observation, configuration, or tests existed.
- The referenced chat available to this session contains only the project path. No earlier technical conclusions were available.
- Original game installation, ownership mechanism, executable version, saves, and connection behavior have not been inspected or tested.

## Work added

An offline metadata export/analyzer and regression tests, plus a repeatable research
procedure. Existing Git history and component folders are preserved. No guessed game
responses or authentication/session implementations were added.

This Windows session encountered Git's ownership guard because the repository was
created under another local account. Git commands use a command-scoped `safe.directory`
exception for this exact project; global trust settings were not changed.

## Assumptions and open questions

The user's PC copy is legitimately owned, as stated in the request. A replacement
backend remains a research objective, not demonstrated compatibility. It is unknown
whether server responses alone can unlock MyCAREER, which authentication dependencies
exist, whether TLS pinning exists, or what Park needs for persistence and synchronization.
The folder names describe intended components, not reverse-engineered interfaces.

## Milestones and evidence gates

1. Record game build, mode attempted, exact error, timestamps, and short baseline/attempt captures.
2. Compare destination metadata and correlate with process connections; repeat observations.
3. Establish request/response framing and state transitions from lawful available evidence.
4. Only then implement a loopback service for a verified exchange and a sanitized protocol fixture.
5. Demonstrate a private MyCAREER session and save round trip on disposable copies.
6. Investigate Park lobby lifecycle, player synchronization, and persistence after the previous gates.

Gate 1 is pending. This toolkit supports it; neither game mode is restored yet.

## Validation in this continuation

All five synthetic regression tests passed using the bundled Python runtime.
TShark was not found on PATH; no real capture export was run. The exporter failure
and file-preservation behavior was tested with a simulated missing executable.
No game launch, network capture, live endpoint request, or game-folder change was made.

## Collaboration checkpoint — October 5, 2026

The project is hosted in a private GitHub repository with `main` as its default branch.
The initial research branch and full commit history were uploaded. Contributor guidance,
issue and pull request templates, and a Windows test workflow are included. PurplePean
was invited; the last verified access state was a pending invitation.

Repository organization adds a project hub, milestone roadmap, area/type/status labels,
and tasks with evidence gates and dependencies. Ownership remains unassigned for the
two collaborators to choose. At useful milestones, affected files will be updated in
place and reviewed changes committed and pushed, following the user's instruction.
This checkpoint changes project organization, not game compatibility.

## UI evidence checkpoint — October 5, 2026

User-supplied screenshots establish the MyCAREER online-required dialog and a subsequent
online-services error code `4b538e50`. Reviewed observations and remaining uncertainty
are recorded in research-notes.md. No network capture accompanied the screenshots;
game build and exact reproduction steps are still needed. Milestone 1 remains open.

## Capture tool setup — October 5, 2026

Wireshark/TShark 4.6.8 was installed using the official vendor package through winget.
TShark version output was verified. Interface enumeration reported that Npcap was
missing and showed only external capture helpers, so local live capture is not ready.
Npcap 1.89 was downloaded from the official site into ignored captures/ and its Windows
signature verified as valid, signed by Nmap Software LLC. Automatic approval review
blocked the combined download/launch action; download and verification completed
separately. The installer has not been launched by the agent. User installation is pending.

After Npcap installation, enumerate interfaces again and verify a short local capture
before recording CONNECT. No game files or saves were changed and no capture was started.

## Capture readiness verified — October 5, 2026

After the user completed installation, the Npcap service was running and TShark
enumerated local adapters. A three-second non-promiscuous Ethernet capture recorded
53 packets and reported zero dropped packets. The saved capture was successfully
exported through TShark and analyzed with the project's evidence tool: 53 metadata
rows, 15 outbound packets, and five destination groups. These are background host
traffic observations, not game endpoint findings. Raw capture, metadata, and report
remain under ignored captures/; addresses and hostnames are not published.

Live capture and the real-file export/report path are now verified. A timed NBA 2K20
CONNECT attempt is still pending. No game process was found during the readiness check.

## First game capture checkpoint — October 5, 2026

Steam launched NBA 2K20; installed manifest build ID 5023733 was recorded. The first
launch/CONNECT-context capture and metadata analysis completed, and the user again
reported error 4b538e50. Candidate DNS hostname nba2k20-ws.2ksports.com was observed
twice, with no AAAA answers in the corresponding responses. See research-notes.md and
endpoints.md for frame references and limitations. Application endpoints and protocol
remain unverified; no replacement server is implemented. The next gate is a timed
CONNECT-only repeat with baseline comparison and process correlation.

## Process-correlated destination checkpoint — October 5, 2026

connect-002 corroborates NBA2K20.exe attempting TCP 104.255.107.132:20217. Local DNS
cache associates this address with nba2k20-ws.2ksports.com. SYN retries received ICMP
TTL-exceeded messages; no completed handshake or application exchange was observed.
This narrows the observed failure to an unestablished connection on this run. Protocol
framing, authentication, profile responses, and MyCAREER compatibility remain unknown.
Frame references and interpretation limits are recorded in research-notes.md.

## Static endpoint checkpoint — October 5, 2026

Read-only executable inspection found an HTTPS `/Session` URL on the captured host
and port 20217. WinHTTP imports were verified from the PE import table; WebSocket
strings and certificate-store imports provide research clues. Captured SYN TTL was
128. See static-analysis.md for explicit limits. No installation modifications,
certificate changes, redirection, or replacement server were made. Request construction
and TLS expectations are the next evidence gate.

## Ghidra setup checkpoint — October 5, 2026

Ghidra 12.1.4 was downloaded from the official release and its published SHA-256
verified before extraction. Eclipse Temurin Java 21 was installed and version output
verified. Ghidra launched successfully; the Java process has the window title
"Ghidra: NO ACTIVE PROJECT". No game binary has been imported or analyzed in Ghidra
yet. Tools remain ignored under captures/; setup is documented in ghidra-setup.md.

## Ghidra import and trace checkpoint — October 5, 2026

The local analysis project now contains an imported NBA2K20.exe database; import/save
were verified. Automatic entry-point analysis timed out at 300 seconds with a function
consistency error. A post-script located the session URL and selected WinHTTP import
addresses but recovered no application functions. Direct-reference scans also produced
no matches for their limited patterns. See session-trace.md for provenance and limits.
Request/response behavior remains unknown. No original game files, saves, TLS settings,
or routing were changed. Follow-up requires targeted call-site analysis or a documented
runtime observation experiment rather than guessed server responses.

## Runtime request checkpoint — October 5, 2026

Hardware-breakpoint observation produced two WinHTTP sequences confirming POST
/Session/login on the recorded host/port, with 592 bytes declared as total body length.
The second sequence appeared after the user reported selecting CONNECT. No body
contents or server responses were recovered. The debugger was detached, breakpoints
cleared, and the game verified as responding. See runtime-observation.md for limits.
Next gate: establish body construction and response parsing from actual caller evidence.

## Body-stream checkpoint — October 5, 2026

Runtime observation identified the request body stream's length and position getter/
setter methods. Live caller disassembly places chunk reading/writing after successful
WinHttpSendRequest. Body contents and serialization remain unknown. See the runtime
notes for addresses and limits. The game process exited before a further reader
inspection; the cause is unverified, and no follow-up debugger attached. No original
files were modified. Next work targets the stream reader and construction references,
with a fresh, bounded game session if runtime evidence is needed.

## Reader layout checkpoint — October 5, 2026

Runtime-006 identified the body-stream reader at RVA 0x1f06920. Its code reads an
initial in-memory region followed by a nested stream, using the two stored lengths
and a position cursor. A nearby setup routine gives targeted construction leads.
Reviewed layout and limits are in body-stream.md. No payload or credential dump was
captured; login field schema and responses remain unknown. No game files were changed.

## Construction trace correction — October 5, 2026

Following the nearby setup lead identified a Content-Length collection lookup and
numeric conversion, rather than a verified login-body buffer. The earlier constructor
interpretation is withdrawn. Executable-section references located initialization
of the observed embedded stream at parent+0xf8. Login-specific builder, segment values,
and response schema remain unknown. See body-stream.md for confirmed instructions,
limits, and the next runtime gate. Read-only sessions detached; game remained responding.

## Login segment checkpoint — October 5, 2026

Runtime-010 recorded total=592, first=592, second=0, position=0 at the observed send
caller after the user's Connect report. The reader and stream vtable matched earlier
observations; parent vtable RVA 0x2b99f30 is a new builder-reference lead. No payload
contents or server response were captured. A debugger conditional syntax error briefly
paused the game; metadata was recovered, breakpoints cleared, and debugger detached.
The subsequent process check found no running game process; exit cause is unknown. See body-stream.md for attribution limits.

## Non-pausing builder-path checkpoint — October 5, 2026

After the user reported a crash, NBA2K20 was relaunched through Steam and verified
responding. ReadProcessMemory code inspection, without debugger attachment, traced
parent vtable slot 0x68 through a setup path that assigns the first stream buffer and
length. A format dispatch references JSON and binary MIME literals; the login's
selected format and fields remain unverified. See request-builder.md for addresses,
provenance, and limits. No game files, saves, network settings or process memory changed.

## Runtime-011 stability checkpoint

A bounded debugger check recorded selector 0xb6c95773 and a 592-byte send on different
threads. Their association remains unverified; do not label login binary from this.
The game was absent after automatic debugger detachment, repeating the runtime-010
stability concern. It was relaunched without a debugger. See request-builder.md.

## Alternate scalar layout checkpoint — October 5, 2026

Non-pausing inspection recovered a restricted 16-byte scalar record layout in the
alternate encoder, including byte-swapped field IDs/values, two type markers, and a
zero terminator. Added a partial metadata-only fixture reader with synthetic tests;
it rejects unsupported records. See scalar-layout.md. Login encoding and field schema
remain unconfirmed. This is analysis tooling, not a working MyCAREER server.

## Security-session builder checkpoint — October 5, 2026

Read-only code inspection located StartRequest's /login versus /update branch,
POST method, alternate encoder selector, and field insertion sites. Three identifier
names match CRC-32 hashes of program strings (USERID, USERNAME, VERSION); other names
remain candidates or unknown. See login-builder.md for provenance and limits.
This strengthens the static login/binary connection but is not end-to-end runtime
verification. No payload values were read. The game remained responding.

## Login-response checkpoint — October 5, 2026

Read-only inspection mapped response format dispatch and security-session result/key
checks. SUCCESS and SESSION_KEY match program literals by CRC-32. The key getter
requires internal type 6 and a nonzero value; result and transport status are separate
checks. Additional structured response data is consumed. See login-response.md.
No successful response was captured, no fabricated key was sent, and no game mode
was unlocked. The game remained responding without a debugger attached.

## Response framing checkpoint — October 5, 2026

The input-front-end lead was identified as compression handling; the actual binary
parser is RVA 0x1d86990. It uses a 16-byte record table, zero-ID terminator and payload
references relative to the area after the table. Eight marker behaviors are documented.
Added a bounded raw/gzip metadata inspector with synthetic malformed/reference/gzip
checks. All 13 tests passed. See response-framing.md for unsupported types and stricter
tool policies. No successful game response or gameplay restoration is claimed.

## Nested login dependency checkpoint — October 5, 2026

Read-only code inspection followed the nested collection into serialization and
file-service save/delete paths using the program literal PLS:fc.bin. A separate
payload loader recognizes several text/compression signatures; its schema remains
unresolved. Mapped the final request cleanup and SUCCESS write without claiming
career-service readiness. See nested-login-data.md for addresses and limits.
No game function was invoked and no cache, save or original installation was changed.

## Final setup consumer checkpoint — October 5, 2026

Mapped JSON-like token handling behind the separate nested loader and followed
the final setup call into a second cf.bin cache path and a further consumer.
The reviewed login path writes SUCCESS without inspecting that setup call's result;
login status alone therefore cannot validate initialization. Updated
nested-login-data.md with exact RVAs, unresolved schema/routing, and next targets.
Read-only inspection left the game responsive; no payload was sent or files changed.

## Configuration lookup checkpoint — October 5, 2026

Followed the parser wrapper and three buffer accessors into identifier-based node
lookups, then mapped the consumer's hash comparisons and conditional cache
invalidation/dispatch. Required property names and registered services remain unknown.
Updated nested-login-data.md with provenance and the next registration-table gate.
This was read-only code inspection with no game requests or callback execution.

## Configuration registration checkpoint — October 5, 2026

Located entry creation/name hashing and reviewed registration arguments for online
session, Neighborhood, MyCOURT, gym and related configurations. The session name's
CRC-32 matches its subsequent lookup identifier. A separate caller-provided collection
has an explicit missing-entry error path; it is not yet mapped to a response schema.
See configuration-registrations.md for exact sites, provenance and next gates.
No configuration contents or credentials were extracted; no response was sent.

## Session input provenance checkpoint — October 5, 2026

Resolved the session routine's separate collection to its fifth caller argument.
Reviewed callers build that input locally; Park/MyLEAGUE diagnostics corroborate
two roles. Confirmed type-6/count-based qword access and a later empty-target error.
Corrected the lead: these identifiers are not established login response fields.
See configuration-registrations.md. No payload values were read or response sent.

## Toolkit validation checkpoint — October 5, 2026

All 15 synthetic tests passed, including new exact one-MiB input boundary checks,
large byte/wide-string reference rejection, and value-independent metadata reports
for all five supported inline scalar markers. Existing checks cover gzip integrity,
truncation, expansion limits, duplicate fields, and malformed payload references.
The installed executable SHA-256 still matches the recorded research build:
cdd757a2f3f123864539750c0dd194c76901eb997e66bc6cd5ec09d69a59c73a.
Game PID 64732 was responding. These checks validate tooling and build provenance,
not server compatibility, save integrity, or working MyCAREER/MyPARK.
No network response was sent and no original game file was modified.

## Built-in session configuration checkpoint — October 5, 2026

Inspected only the structure of the built-in session text and retained 15 property
names, primarily retry/timeout/heartbeat settings. Strict JSON parsing rejected the
literal, so it is not promoted as a valid JSON fixture. Completed the conversion
routine's cached-node and sequential parsing paths through three sources; merge
precedence and source population remain unresolved. Updated registration notes.
This does not provide a player/career response schema. No values were published.

## Direct login service consumer checkpoint — October 5, 2026

Traced blob field 0xb5017d25 through binary decoding into service configuration
installation. An exact AddServiceConfiguration diagnostic identifies the receiver
role. Documented nonzero service identifiers and reviewed configuration processing;
field names and complete nested framing remain unresolved. No profile load was
established in this branch. See login-service-consumer.md for provenance and next gate.

## MyCAREER read-path validation checkpoint — October 5, 2026

All 15 offline toolkit tests passed. Read-only inspection identified distinct remote
enumerate/download request IDs, SUCCESS checks, a capped count, and three indexed
fields copied into 24-byte enumeration slots. No live request was invoked; endpoint
dispatch and numeric-array framing remain unresolved. See mycareer-remote-read.md.
No upload/delete operation, save access, or game modification occurred.

## MyCAREER request dispatch checkpoint — October 5, 2026

Resolved the normal constructed manager's virtual request slot to 0x1ef7ef0.
It checks session-related state and looks up a configured service before creating
the request. Missing state/service have distinct errors. Mapped field insertions
without reading credential values. Alternate manager selection and endpoint mapping
remain unresolved; no live career request ran. See mycareer-remote-read.md.

## Career endpoint construction checkpoint — October 5, 2026

The selected service entry is copied into the request fields. Setup requires two
strings and reads a format selector; mapped their transport argument flow and
explicit missing-string errors. URI is a hash-name candidate, not an exact literal
match. Concrete career endpoint/method/format values remain unknown because they
come from service configuration. No live request or fabricated response was sent.

## Runtime career service-entry checkpoint — October 5, 2026

A bounded read-only metadata snapshot confirmed the normal service manager vtable
and an empty service list. Career enumerate/download entries were absent. No session
keys, endpoint strings, profiles or saves were read. Plain-file inventory did not
locate a service config; packed sources remain unexamined. No actual entry recovered.
See mycareer-remote-read.md. The game remained responding and unmodified.

## Service array and local-loader checkpoint — October 5, 2026

Resolved the indexed copy routine: one service record is assembled by selecting
one index from each source field and writing destination index zero. Confirmed
LoadLocalServiceConfigurations by its exact diagnostic and mapped its five required
fields, text-parser call, and array-building setters. DEBUG mount location and live
activation remain unknown. This corrects the earlier vague nested-item description;
no compatible service response or real endpoint has been recovered. Read-only code
inspection left the game responding; no game files or saves changed. See
login-service-consumer.md for RVAs and explicit limitations.

## Local service loader activation and mount checkpoint — October 5, 2026

Mapped the loader's call inside login service installation and confirmed local
records override matching server IDs or add missing IDs. Bounded runtime provider
metadata resolves DEBUG -> TMP, backed by TMP.BIN under Steam's local user-data
folder. The physical file exists (2 GiB); its service-config entry contents and
existence remain unverified. No container extraction or modification occurred.
See local-service-routing.md for routing evidence and a bounded index-lookup plan.

## Active service-config index checkpoint — October 5, 2026

Traced directory and basename lookup, including exact comparison semantics.
Two bounded read-only snapshots found one active TMP root entry and no exact
vcservicelist.json match. This establishes current runtime-index absence only;
no exhaustive disk scan or payload extraction occurred. The game stayed responsive
and all original files remained untouched. See local-service-routing.md. Next
independent schema work is offline service-array framing, not a live override.

## Offline service-array validator checkpoint — October 5, 2026

Confirmed the decoder appends repeated field records at the existing element
count; no new array marker was needed for the reviewed identifier/string types.
Added service_fixture.py with metadata-only shape checks for five-field synthetic
arrays. Four tests cover ordering, value exclusion, gzip, malformed shapes, size
bounds, and invalid references; all 19 tests pass. No live response was sent and
no original game/container/save changed. See service-array-fixtures.md.

## Runnable loopback fixture transport checkpoint — October 5, 2026

Added a deterministic invented two-service fixture and a runnable loopback HTTP
server. Integration tests transfer raw/gzip-compatible binary records over actual
HTTP and confirm that game login routes return 501 without reading/echoing bodies.
All 22 tests pass. A separate hidden server process started on 127.0.0.1:20218;
its health endpoint reports game_compatible=false. No game traffic redirected.
Completed the Windows HTTP call trace: 12bbf3ab supplies the formatted URL;
a78a16c7 supplies the HTTP method. Corrected earlier stack-argument numbering.
See research-server.md and mycareer-remote-read.md. Actual service values, accepted
login, profile/career persistence and MyPARK gameplay remain missing.

## Nested synthetic login subset checkpoint — October 5, 2026

Added a three-field invented login subset with nested service fixtures and a
metadata-only inspector. Confirmed unsigned-qword setter constructs internal type
six, matching the session getter. Five new tests cover compressed nesting, scalar
checks, malformed data, value exclusion and HTTP transfer; all 27 tests pass.
Restarted only the project research server, then verified the new route over
loopback. Game login remains refused by that server; no game response delivered,
credential read, save changed or original container modified. See login-subset-fixtures.md.

## Live loopback login checkpoint — October 23, 2026

Confirmed repeated POST requests to `/Session/login` reached a project-only
listener on `127.0.0.1:20218`. Routing used a temporary process-memory pointer
swap of the initially empty URL override (feature ID `BFAC7149`); each completed
probe verified restoration of the original pointer. No original executable,
save, certificate, DNS or firewall configuration was changed. The process-private
URL allocation is retained until process exit to avoid dangling in-flight reads.
This remains an ignored, build-specific experiment, not a supported setup tool.

The listener sent deliberately unsuccessful binary fixtures, both raw (32 bytes)
and gzip (35 bytes), using HTTP 200. The raw fixture contains result `0BADC0DE`.
The client wrapper's decoded result instead became `73AC8522` (CRC32 of
`NOT_IMPLEMENTED`). Thus request arrival and server writes are confirmed; client
acceptance or parsing of our fixture is not. No successful login, MyCAREER entry,
profile persistence or MyPARK operation has been demonstrated.

The latest bounded metadata sample found the corresponding request object via
wrapper manager+8 and request ID+10, traversing manager+48's list using node+38
and matching node+48. Its vtable RVA was `2B99F30`. One sample showed HTTP-status,
result, latched-result and inbound-length fields all zero before the wrapper
returned `NOT_IMPLEMENTED`. This transient sample does not establish the final
HTTP status or the origin of that error. Earlier attempts incorrectly treated
the wrapper's numeric request ID as a parent pointer; those observations did not
provide parent metadata.

Static follow-up: request vtable slot+68 targets `1F06C30`, which invokes
`1F06CA0`; on failure it records result at +80/+84 and calls completion routine
`1F078A0`. Next: trace the transport completion and first assignment of
`73AC8522`, distinguishing transport/callback errors from fixture-decoder errors.
Continue negative-response tests before any success path that might persist data.
Raw request bodies, authentication values and game binaries remain excluded from Git.

## Confirmed negative login response — October 23, 2026

A follow-up using the identical 35-byte gzip fixture plus the response header
`VCFIELDLIST_SIZE: 35` changed the observed wrapper result from `73AC8522`
(`NOT_IMPLEMENTED`) to the deliberately supplied `0BADC0DE`. The session error
also became `0BADC0DE`; the request's inbound length was observed as 35.
The original runtime URL pointer was restored and verified afterward.
This demonstrates local response decoding for this negative fixture, not a
successful login, authentication scheme, session lifecycle or playable mode.

Code evidence: callback `1F067E0` selects `VCFIELDLIST_SIZE` for binary format
`B6C95773` and `Content-Length` for JSON. It stores that length at request+140
and allocates request+138 for nonzero lengths and HTTP 2xx. The missing header
explains the absent buffer in the prior tests; the successful negative-code
observation is the stronger evidence. The exact first unsupported callback in
the no-header case has not been dynamically identified.

Added an explicit `--negative-login` mode to the loopback research server with
this failure envelope and header. It bounds and discards request bodies without
logging or interpreting them. Default mode still refuses POST requests with 501.
All 28 tests pass, including real HTTP checks of the negative result bytes,
protocol header, body-size limit and rejected framing. Next is mapping the
minimum successful session response and its persistence effects before trying
success against the original installation. MyCAREER and MyPARK remain unavailable.

## Session-key gate checkpoint — October 23, 2026

The RESULT-only SUCCESS fixture was accepted by the response decoder, then the
security session returned 6513AD58 (missing nonzero SESSION_KEY), matching the
reviewed branch. Runtime routing was restored. Added the mutually exclusive
--missing-session-key research-server mode; all 29 tests pass. No nonzero key or
complete successful login was sent. Identified PLS: as selector C453733F, tying
the reviewed cache paths to host Steam local data. The user authorized a separate
VM clone for subsequent isolation; see isolated-login-test.md for prerequisites
and limits. A complete session and playable MyCAREER remain unverified.

Created the authorized independent Windows VM clone in ignored project storage,
verified both shared folders are read-only and exclude host Steam userdata, and
took a powered-off baseline snapshot. The source VM remains powered off and its
reviewed display settings are unchanged. The clone has not been booted; graphics,
Guest Additions, Steam entitlement and game launch are still unverified.

## Minimal local security session checkpoint — October 23, 2026

At the user's request, made and SHA-256-verified a closed-game backup of all 15
Steam/game-settings files (6,194,965,761 bytes), retained under ignored captures.
Created a separately verified working copy. A bounded host experiment temporarily
routed the login URL and the known PLS physical root to project-local destinations.
The two-field SUCCESS/nonzero synthetic-session response was decoded; the session
error became zero, pending request cleared, and the test value was installed at
session+1B0. Both temporary pointers were restored and verified.

MyCAREER still reports an online/connection requirement. The active service list
is empty, including the known career enumerate/download entries. This is low-level
session acceptance, not a complete authenticated application login or playable mode.

Immediate pre/post original-file metadata did not change, but content comparison
with the earlier backup found TMP.BIN and remotecache.vdf different; the other 13
files match. Timing cannot separate startup writes from test writes. Provider-root
redirection does not isolate already-open handles. The verified original backup
remains intact. See host-session-test.md for exact evidence and next gate.

## Concrete account-data bootstrap lead — October 23, 2026

Mapped a separate application check: its first controller currently passes, but
its account-state getter returns 0 where the reviewed zero-argument branch
requires 2. Traced the account updater to GetAccountData, service ID 010A933A,
with a dedicated missing-service return before transport. Its response completion
also compares field 01CAAEE8 to the current platform user before mapping SUCCESS
to state 2. No account data or identity values were read or fabricated.

Added a one-entry loopback service fixture and independent wire-value checks;
all 30 tests pass. The session's separate sync-manifest callback also has two
omitted fields; their role in connection readiness remains uncertain. The new
catalog has not yet been installed or requested by the game. A fresh-game local
failure probe is prepared, awaiting normal game exit. See account-bootstrap.md.

## Account service installation and local request — October 23, 2026

The fresh-game session accepted a 163-byte gzip login response containing the
one-entry account catalog. Bounded runtime inspection confirms service 010A933A
is installed, and a POST reached its invented loopback account-data URI. Added
query-insensitive path classification without reading/logging query values, after
the exact-path listener missed an incoming POST. The listener sent a deliberate
failure envelope; account state remains 0 and decoded account-result sampling
is inconclusive. Both temporary runtime pointers were restored and verified.

Added the opt-in --negative-account-data endpoint with integration tests; all 31
tests pass. This is the first verified downstream service request, not connected
MyCAREER or a valid account response. See account-bootstrap.md for limits.

## Minimal account response implemented — October 23, 2026

Traced identity fallback to the pre-dispatch local platform-user copy and built
an explicit --minimal-account-data server mode containing only RESULT=SUCCESS.
No account identifier/name is read or returned by the server. All 32 tests pass,
including exact response bytes, query handling and unrelated-login refusal.
Corrected the account reply observation offset to wrapper+38, rather than the
security-session subclass's +40.

The first live observation did not receive an account POST and therefore did not
exercise the new response. The client's persisted result maps to WinHTTP 12029;
listener health and installed URI/method equality checks passed. Known cache
routing was restored and verified. A continuous fresh-session retry is prepared,
awaiting normal game exit. No account-state success or MyCAREER entry is claimed.

## Minimal account response accepted by the game — October 23, 2026

The live account POST received the tracked 35-byte gzip RESULT-only success.
Read-only observation confirmed decoded RESULT=504521A8 and account state 0 -> 2,
with final state 2. The temporary PLS root pointer was restored and verified.
All 32 tests pass. The preceding combined harness had a query-path classifier
mistake; that failed attempt is recorded separately in account-bootstrap.md.

This is account bootstrap progress, not verified playable MyCAREER. Next check
is entering MyCAREER and identifying any further service/data requirements.

## MyCAREER UI follow-up — October 23, 2026

User confirmed a profile synchronization failure followed by the MyCAREER online
requirement. Account state remains 2 and sampled controller conditions pass; the
reviewed helper does not explain the actual UI rejection. Further tracing of
profile sync and the UI call path is required. No playable MyCAREER is claimed.


## Missing profile enumeration routing identified — October 23, 2026

The sync frontend's stored E16F9883 matches its enumeration-start failure path.
Starter 1636A00 requires service 8C8B8BF4, confirmed absent from the live catalog.
Added an opt-in two-entry routing fixture and tests (33 pass). Response schema
remains unresolved; the callback rejects a zero BCA73CB1 qword. A deliberate
failure routing experiment is prepared but not run. See account-bootstrap.md.


## Automatic profile enumeration reached local server — October 23, 2026

Fresh startup installed the two-entry catalog and sent account plus user-data
enumeration POSTs automatically. The deliberate enumeration failure produced
the profile-sync warning reported by the user. Account remained state 2; final
security-session error was 0. Temporary URL/cache routing was restored and
verified. Response schema remains unresolved; no successful profile sync claimed.


## Sync transfer dependencies traced — October 23, 2026

Read-only review confirms BCA73CB1 is checked as a nonzero numeric qword.
Mapped the later 31561019 result to upload-start failure paths; exact historical
callsite remains unproven. Identified separate download CA7A1109 and upload
8290B650 services, neither installed or exercised. No profile fields were
invented, no transfers enabled, and no runtime writes made in this pass.


## Empty profile-list shortcut ruled out — October 23, 2026

Traced BCA73CB1 as an enumeration count and confirmed the userdata-specific reader
rejects zero. Traced the generic response-to-callback handoff and metadata copies.
An empty-list SUCCESS is therefore not the next useful unlock test. Coherent
profile metadata/content remains required and unresolved. This pass was read-only;
no server response, save operation or runtime state change was introduced.


## Profile bundle format and offline inspector — October 23, 2026

Traced userdata download through F28260/F28300 and upload through E7EB90.
Recorded outer signature, table extent, section descriptor traversal and limits
in profile-bundle.md. Added a read-only partial structure inspector with
synthetic malformed-input and payload-suppression tests; all 36 tests pass.
No real profile payload was inspected, sent or loaded. Full section semantics
and a successful profile response remain unresolved.


## Userdata section schema mapped — October 23, 2026

Located registered section 01B49992, destination extent 461C8 and static schema
3308480. Bounded read-only traversal found 237 top-level descriptors; saved only
handler RVAs and memory offsets in userdata-schema-metadata.json. Traced nested
serializer callbacks and added section ID reporting to the offline inspector.
All 36 tests pass. Wire widths, transforms and usable profile content remain
unresolved. No save values were read and no runtime writes were performed.


## Unsigned bit primitives implemented offline — October 23, 2026

Traced scalar dispatch and both modes of writer 1D52350. Added explicit-order
unsigned bit packing/reading with independent fixed vectors and invalid-input
checks; all 40 tests pass. Enriched 237 static descriptors with raw type/shift/
width metadata. Active profile bit order, full type dispatch and transforms
remain unresolved. This is not a complete profile encoder or game-ready response.


## Bundle preflight checksum validation — October 23, 2026

Traced F3DF60 preflight before unpacking, confirmed BNDL section signatures and
three checksum spans. Verified the full CRC table against IEEE CRC-32 using
read-only code metadata. Added opt-in checksum verification, signature checks
and corruption/bounds tests; all 43 tests pass. No game saves read or changed.
Profile semantics and a game-accepted success response remain unresolved.


## Existing local profile candidate prepared privately — October 23, 2026

Decoded preserved EBNH local saves offline using code-derived wrapper behavior
and a known cipher-vector check. UserData passes bundle checksums. Confirmed
local and online registrations share schema/type/extent, then prepared an ignored
private candidate changing only the section ID. Added a guarded candidate helper
and tests; all 45 tests pass. No profile bytes or cipher material published, no
original files changed, and the game has not received this candidate. Download
framing and metadata must be resolved before live testing.


## Synthetic download framing probe prepared — October 23, 2026

Resolved internal CONTENT_SIZE/CONTENT_ID mapping, traced download callbacks and
prepared a three-route synthetic test with invalid profile bytes. Proposed
metadata-prefix/stream framing is tested offline but not yet game-verified.
All 48 tests pass. The private real-profile candidate is not read or served by
this test. Fresh game launch is required to install its routing catalog.


## Download framing reached expected unpack failure — October 23, 2026

Automatic listing/download POSTs consumed a proposed 35-byte metadata prefix
plus 29 invalid bytes. Later frontend state is 8AF724B8/BE291E3C, matching the
reviewed bundle-unpack failure path. Account remains accepted. URL/cache pointers
were restored and verified. Real candidate was not served. Before a valid-profile
test, trace the registration destination and profile commit/write path.


## Profile staging and application boundary traced — October 23, 2026

Traced download into separate callback-owned userdata, then global staging and
AC7950 application to primary userdata. Normal sync is not project-only isolated.
A bounded live invalid-data test changed only the temporary callback generation
to cancel completion; global generation stayed unchanged and no staged userdata
appeared. Account accepted; URL/PLS pointers restored. Real candidate not served.
See profile-write-path.md. A stage-only candidate decode test needs independent
native-result observation; normal profile application remains deferred.


October 23: guarded invalid-download observer validation completed. Polling the
short-lived job missed the native unpack failure and is insufficient to prove
profile acceptance. Real candidate remains unserved. See profile-write-path.md.

October 23: exact native observer passed its repeat negative test: invalid payload
returned EAX=0, debug registers restored/read back, debugger detached, game stayed
responsive, and no staged userdata was found. Temporary routing restored. Real
candidate still unserved; MyCAREER not yet available.


October 23: guarded backed-up profile candidate served to the native temporary
unpacker for the first time. Native return false, preflight detail 4. Clean
debugger detach/routing restoration and no staged userdata confirmed. Candidate
not accepted; MyCAREER remains unavailable. Exact preflight failure branch is
next; code 4 alone does not identify it. See profile-write-path.md.


October 23: exact candidate rejection localized to declared table length 99480
versus native R8 input length zero at preflight (F3DFE6/F3DFE9 -> code 4). Signature
and alignment passed. Wire sizes are nonzero; length propagation/mapping remains
to investigate. Clean detach/routing restoration and no staged userdata confirmed.


October 23 milestone: missing download metadata field 53D25BE9 found. Completion
callback replaced job size with zero when omitted. Correct length enabled guarded
native decode of the private candidate: EAX=1/preflight=0. No staging/application,
clean debugger detach, restored routing and responsive game confirmed. Synthetic
fixture updated; 48 tests pass. MyCAREER and normal sync/save remain unverified.


October 23: fresh closed-game backup verified (15 files, about 6.2 GB) after an
initial stability failure. Added bounded save-lab staging helper; 11 remote and
settings copies hash-verified (about 3.9 MB). Research clone snapshot taken and
headless boot check started; Windows logo observed. Full save isolation/guest
game compatibility remains unverified. See save-application-lab.md.


Research clone follow-up: Windows setup error dialog confirmed, so guest game
launch is blocked before NBA2K20 testing. Clone state saved; pre-test snapshot
retained. Original VM untouched. Windows guest repair/replacement is next.


October 23: switched to backed-up host tests at user's explicit direction;
VM installation saved/stopped. Fresh 15-file backup verified. Unguarded profile
download reached staging and consumption; optional news screen appeared, but
MyCAREER still says online required. Connected low-level/account state persists.
Bounded listener completed and routing restored. Exact frontend gate unresolved.


October 23: MyCAREER online-required screen reproduced during extended listener
test; independently confirmed listener still running on localhost:20218. Profile
staging consumed and low-level/account connected states remain. Listener lifetime
alone does not explain rejection. Exact frontend gate is the next investigation.


October 23: observed 11516A0 rejection branch during reported MyCAREER attempt;
no hit captured, clean debugger detach/register restoration. Adjacent game-state
checks remain unproven leads. MyCAREER gate still unresolved; no state forcing.


October 23: enclosing sync-return debugger test inconclusive after game exit.
No-debug repeat remained responsive and reproduced state 0->1 with consumed
staging. Native full-sync return and MyCAREER gate remain unresolved. No new
response aliases or forced online flags introduced.


Closed-game host audit: 12/15 baseline files match; remotecache.vdf, TMP.BIN and
UserData changed, none missing. Recovery baseline retained. No-debug harness
routing restored and game closed normally. MyCAREER remains blocked.


October 24: new verified 15-file backup, 48 tests pass. Retry still shows online
required despite accepted account/profile responses and valid frontend account
state. Identified static missing-service lookup boundary; live observation
inconclusive after game exit, no service ID captured. Connection remains blocked.

October 24 offline investigation: acquired code-only read-only snapshot through
normal game launch, then closed normally. Located composite predicate 1317F80:
primary userdata, account=2, platform=1, additional 163D840 check, sync state
nonzero. Additional check remains unreadable/unmeasured; exact MyCAREER callsite
not established. Startup routine also maps 52ACF7B8 to D297E994. See
connection-predicate.md. No debugger, flag forcing or new guessed endpoint.


October 24 implementation checkpoint: consolidated accepted login/account/profile
response subset into opt-in repository server (--profile-bundle). Loopback-only,
bounded requests, profile checksums, actual-port catalog and download length field
covered by tests. Health exposes route counters only. Added read-only build-checked
connection metadata inspector and requirements matrix. 56 tests pass (one earlier
Windows socket abort was not reproduced on full repeats).

Live core-server run accepted login/account/profile and consumed staging. All
metadata conditions of shared predicate 1317F80 pass. Additional 163D840 check
resolved to connected-library/account/platform checks. User reported game exit
following observed Session/update request; no cause established. Tracked update
response now deliberately 501, not an unverified login alias. No further live
retry started after crash. MyCAREER/MyPARK and full session lifecycle incomplete.


October 24 offline renewal checkpoint: traced shared login/update completion
handler. SUCCESS and nonzero SESSION_KEY are required; missing service catalog
skips its loader. Added a separate minimal --session-update opt-in, retaining
synthetic key 1 and omitting catalog/profile payload. Default stays 501. This
narrows the response contract; live acceptance and the game-exit cause remain
unconfirmed. No game launch or save changes during this checkpoint.
Validation: all 59 offline unit tests pass; diff whitespace check passes.


October 24 no-debug renewal run: fresh 17-file / 6195347727-byte verified backup.
Accepted login/account, two profile enumeration/download cycles, three minimal
session renewals; security error zero and session key retained after completion.
Game survived the bounded test; user still reported MyCAREER online required.
Runtime URL/cache pointers restored and verified; game closed normally. Added
read-only session booleans/error to connection inspector without key output.
Found career landing script bindings, but exact main-menu rejection remains
unresolved. Renewal alone is insufficient; do not repeat unchanged menu tests.
All 59 offline tests pass after the live run.

Closed-game audit against this fresh backup: 12 files match, three changed
(remotecache.vdf, local/TMP.BIN, remote/UserData); two old CrashReport files are
absent from active settings but preserved in the verified backup. No automatic
rollback performed. Game and listener both stopped.

Preserved pre-test minidump is timestamped 2026-10-24 09:50:15 UTC, exception
80000003 at game RVA 1DB2B3F. Companion text records RBX=887A0005, which Microsoft
defines as DXGI_ERROR_DEVICE_REMOVED. This is a graphics/device-loss lead, not
proof that it caused every earlier exit or that session replies were involved.
No driver or graphics settings were changed. Raw report/dump stays ignored.


October 24 offline menu-resource checkpoint: located exact MyCAREER entry error
in english.iff / TEXT.VCLOCALIZEDATA, UTF-16LE resource byte offset 6F77F0.
Added bounded read-only locator; no asset bytes committed. Qualified the earlier
career landing-action chain as unconfirmed/story-scene adjacent, not the exact
main-menu gate. Localization lookup ID and selecting branch remain unresolved.
Game remained closed; no installation/save writes or additional live retry.
All 63 tests pass. See mycareer-menu-message.md for reproducible inspection.


October 24 exact dialog-path checkpoint: recovered grouped localization mapping
and key 8741C8BD for the exact MyCAREER message (cross-check MyTEAM 0629B35F).
Verified selecting instructions at 1315720 / 1315838 call predicate 13154B0.
Additional exact requirement is primary userdata DWORD +28558 != 0, alongside
configuration/restriction checks. Successful native userdata upload sets this
field at 257C1E; failed upload clears it at 257CD2. No flag was forced.
Read-only inspector now reports its boolean. Group-index tool validates all
128257 sorted IDs and text bounds; 67 tests pass on synthetic fixtures.

Fresh 15-file / 6194965764-byte backup before 240-second no-debug measurement.
Login/account/profile/one renewal accepted; shared predicate metadata all true,
security error zero, primary field remained zero. Staging still pending at final
sample: post-application value is unverified. Both runtime URL/cache pointers
restored and verified; game exited via normal close. No playable MyCAREER claimed.
Next: completed application plus real upload/persistence semantics. See
mycareer-menu-message.md for branch chain and explicit limitations.

Closed-game hash audit: 13 baseline files matched, 2 changed, none missing.
Private detailed audit retained under captures; verified backup unchanged.


October 24 upload transport checkpoint: added --upload-probe, requiring explicit
profile mode. Advertises confirmed upload service 8290B650 instead of download,
returns deliberate empty enumeration, consumes bounded upload and returns binary
0BADC0DE failure. No upload success, persistence or profile serving in this mode.
Health retains counters/length/format hint/numeric boundary only. Default unchanged.
All 72 offline tests cover framing, opt-in boundaries, failure semantics and privacy.

No-debug live run reached two upload attempts, 84232 bytes each, reported
VCFIELDLIST_SIZE 208. Deliberate failures produced 044B01E6/E7452199; entry field
stayed zero and security session error zero. Both routing pointers restored,
normal close succeeded. UserData changed: refreshed verified 15-file backup
before the next private payload-only capture. No playable MyCAREER claimed.


October 24 real-storage milestone: after a verified 15-file backup, the loopback
server validated native online bundles and acknowledged uploads only after durable
storage/readback. Four uploads committed; primary profile entry field became true,
result was SUCCESS, security error zero, and three session renewals completed.
User reported no error, a MyCAREER cutscene, then MyPLAYER appearance setup.
Confirmed blocker: typed first/last names do not remain after confirmation.
Its cause is not established. Playable career and save/reload remain unverified.
81 offline tests passed, including restart round trip and injected storage failures.


October 24 name-validation milestone: added opt-in service 0635C793 with bounded
local name syntax validation and per-name boolean responses. Two live responses
completed, three session renewals retained zero security error, and the user's
screenshot shows the completed PASS-FIRST WING build with Start MyCAREER. The
name-entry blocker was passed in this test. Native saved-profile download also
occurred after restart; staging remains present in sampled metadata, so do not
claim completed career save/load. Gameplay is still pending. Names are not logged.


October 24 intro-skip investigation: found native skip-to-NBA prompt 8ECBDE37
and career-start selecting branch 47D41A. Static schema descriptor 20 confirms
primary userdata +27C1C is CanSkipPreludeStory (D34358D1), currently nonzero in
the user's profile. Existing skipped-prelude team picker and contract references
are present. No profile values changed; native skip/team/season path not yet
executed. See prelude-skip.md. Preserve current career for the next test.


October 24 private VC checkpoint: configured 100000 per completed NBA game and
added opt-in SQLite reward ledger with transactionally idempotent schedule-game
credits and restart persistence. All 92 tests pass. Native earn/balance callbacks
located, but game-completion adapter and in-game balance updates are not wired;
no actual 100000-VC game payout claimed. See career-rewards.md.

User screenshot also confirmed the native skip-intro prompt and NBA team picker.
The 750 displayed is a contract reward rather than a team joining fee. Choosing
team, rookie-season initialization and career save/reload remain unverified.


October 24 native VC transport checkpoint: fresh login, one balance request and
one durable userdata upload observed. The user reached the regular career hub
after skip and team selection, without playing the intro/draft. Added opt-in
balance response and deliberately failing earn shape probe; no earn request or
actual payout yet. Career save/reload and completed NBA-game reward remain open.


October 24 resumed upgrade investigation: mapped price service 5978B00C and
per-item callback response keys. Added opt-in negative price transport probe with
bounded shape-only diagnostics and no quotes/purchases/debits. All 94 tests pass.
Fresh 16-file backup verified before relaunch. Live request and actual upgrade
pricing/purchase persistence remain pending; see attribute-upgrade-pricing.md.
