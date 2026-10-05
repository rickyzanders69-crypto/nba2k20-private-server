# Configuration registrations — October 5, 2026

Status: code-derived registrations, not recovered server configuration or working
MyCAREER/MyPARK. RVAs apply to the executable hash in static-analysis.md.
The game remained running during read-only code/image-constant inspection.

## Registration and population

Routine 0x1cf2d10 looks up an entry by the supplied name through 0x1cf2640 and
creates one through 0x1cf16f0 if absent. The creation routine grows receiver+0x30's
pointer array, allocates a 0x38-byte entry, stores its owning receiver at entry+0x10,
and hashes the supplied name through 0x1d375f0 into entry+0x18 at 0x1cf183f.
Receiver+0x50 is the entry count; receiver+0x54 is capacity.

The registration routine compares the supplied text with entry+0, replaces that
text when changed, and updates its hash at entry+0x1c. Its event path uses
identifier 0xe0287d34. Text supplied at a registration site may be built-in/default
configuration; its content and precedence against server-supplied data require
separate inspection. The registration name is not automatically a required
login response field.

## Reviewed names

Each name below is an exact image literal loaded into the registration function's
name argument (r8), rather than a guessed hash reversal. This is a selected catalog,
not a complete inventory. Raw byte searches produced candidate call sites; the
listed sites were checked as decoded instructions and argument construction.

| Name | Literal RVA | Registration call RVA |
| --- | --- | --- |
| VCONLINE_SESSION | 0x2b9e508 | 0x1f0aee7 |
| NEIGHBORHOOD_EXPERIENCE | 0x218b8d0 | 0x4142e5 |
| MYCOURT | 0x2955850 | 0x1587a8f |
| GYM_CONFIG | 0x29600d0 | 0x1597b94 |
| ADHOCLOCKERROOM_CONFIG | 0x207e3c8 | 0x23c06c |
| TIMEOFDAY_CONFIG | 0x217f940 | 0x3ea239 |
| EVENT_PRIZE_MENU | 0x2189fd0 | 0x40514b |
| REP_PROGRESSION_MENU | 0x22aaa50 | 0x7382f4 |
| WHOSONLINE_MENU_CONFIG | 0x28ef5c0 | 0x1292c1c |
| VCONLINE_EVENT_RATE_LIMITER | 0x2ba0f88 | 0x1f22d4e |
| VCTELEMETRY_EVENT_RATE_LIMITER | 0x2ba13b8 | 0x1f23b99 |

The names suggest subsystems but do not establish playable game-mode dependencies.
No configuration values, account information or session keys were extracted.

## Session configuration consumer

Routine 0x1f0ae60 registers VCONLINE_SESSION at 0x1f0aee7, then requests identifier
0x8ec29c57 through 0x1cf2490 at 0x1f0aef4. Independently computing CRC-32 of the
exact program name gives 0x8ec29c57, corroborating the name/identifier link.

The subsequent code uses another collection and looks up identifier 0x3a60fe52
through 0x1ced530 at 0x1f0af0d. A zero result leads to error identifier 0x335b2040
through 0x1f0be30 at 0x1f0af26. A nonzero result supplies a count extracted from
its header and an iteration through 0x1cea9c0 at 0x1f0af95. Another conditional
lookup uses 0x2e6bc5cc at 0x1f0af57/0x1f0af6f.

The inspected section does not prove those latter identifiers are JSON properties
inside VCONLINE_SESSION: the collection used there comes from a saved caller
argument. Their names, exact types, and relation to the registered configuration
remain unknown. Keep those evidence paths separate.

## Event subscribers

Decoded construction sites pass event 0xe0287d34 to 0x1d4a4c0 at 0x1af257,
0x1b2177, 0x1cd867d, 0x1f22d02 and 0x1f23b5a. The last is constructed beside
the telemetry rate limiter. This supports a shared event subscription mechanism;
actual callbacks and resulting service behavior still need virtual-target tracing.

## Next evidence gate

Trace the caller-provided collection used by 0x1f0ae60 and getter 0x1cf2490 to
separate configuration lookup from service/session input. Inspect the built-in
configuration's structure without treating defaults as a captured server response.
A loopback test remains pending a supported response schema and isolated cache/profile
handling. No game file, cache or save was modified and no fabricated response sent.

## Session input provenance follow-up

The prologue of 0x1f0ae60 saves three registers and sets rbp relative to rsp.
Its read from rbp+0x14c0 at 0x1f0aef9 resolves to the incoming fifth argument
(stack argument at entry rsp+0x28). It is distinct from the configuration object
returned by 0x1cf2490, which is saved at rsp+0x60.

Four decoded direct callers were found at 0xb0254e, 0xf75e57, 0x13be994 and
0x164245d. This is not a complete inventory of indirect callers. At 0xf75e57
and 0x13be994 the fifth argument is a stack-built field collection. Surrounding
code inserts fields into that collection before the session call. For example,
the 0xf75e57 caller inserts field 0xe301c3ff through the byte-data setter
0x1cf0400 at 0xf75e0e and field 0x7e496427 through identifier setter 0x1ceed90
at 0xf75e30. Its diagnostics identify `TK_WORLD::SERVER::Connect`.
The analogous caller's diagnostics identify `MYLEAGUE_ONLINE_WORLD::SERVER::Connect`.
These are code-derived caller roles, not proof of a live Park connection.

The larger caller with `VCSPORTS_ONLINE_SESSION::Create` diagnostics builds field
0x3a60fe52 through qword setter 0x1cf1140 at 0xb01a6d and another branch at
0xb01e40, then supplies its collection as the fifth argument at 0xb0254e.
This establishes local construction in those branches; it does not establish
where the supplied qword value originally came from or its semantic name.

Getter 0x1ced530 accepts only entries whose header low five bits equal 6
(0x1ced573..0x1ced57c). The session entry lookup of 0x3a60fe52 therefore fails
for a missing entry or a different internal type. Its count is extracted from
header bits 5..30. Accessor 0x1cea9c0 checks the index against that count and
reads an aligned qword slot. A count of zero bypasses initial iteration, but later
code checks the populated target object and can take error 0x65c6458a at
0x1f0b187. An empty numeric array is not established as sufficient initialization.

The configuration lookup 0x1cf2490 searches registered entries by entry+0x18 and
calls 0x1cf1f50 on a match. The latter returns a cached parsed node if present,
otherwise allocates and begins constructing it from entry text and buffer-derived
values. Its merge/conversion details remain incomplete.

Correction to the earlier lead: 0x3a60fe52 and 0x2e6bc5cc must not be listed as
required login response fields. They are session-start input identifiers in a
caller-supplied collection. A response schema requires tracing actual response
consumers, separately from locally built connection/session inputs.

Next targets: complete 0x1cf1f50's configuration conversion and inspect the
registration's built-in VCONLINE_SESSION text structure. In parallel research,
trace the original sources of the locally inserted session qwords. No live payload
values were read, callbacks executed or game files changed in this follow-up.

## Built-in text and conversion order

The name argument for VCONLINE_SESSION at 0x1f0aed6 is paired with a text argument
loaded at 0x1f0aecc from image RVA 0x2b9dbd0. A bounded read of that image literal
found 1,040 characters. Strict Python JSON parsing rejected it. A property-name
scan found the following quoted names followed by colons; this is lexical evidence,
not a validated schema or assertion that all names are required:

- CONNECT_TIMEOUT
- MATCH_CONNECT_RETRY_SECONDS
- MATCH_MAX_CONNECT_RETRIES
- MATCH_MAX_RETRIES
- MATCH_RETRY_SECONDS
- MAX_MISSING_HEARTBEAT_SECONDS
- MAX_TEST_FOR_ECHO_RETRIES
- NUMBER_OF_TEST_FOR_ECHO_PACKETS_BEFORE_WE_REMOVE_LEADER
- PROAM_GAMEDAY_TOURNAMENT_PARTICIPANT
- RELAY_NUMBER_OF_RETRIES
- RELAY_POLL_TIMEOUT
- RESET_MACHINE_LIST_ON_ALL_NEW_MATCH_STATE
- SECONDS_BETWEEN_HEARTBEATS
- TEST_FOR_ECHO_RETRY_SECONDS
- THREAD_SLEEP_SECONDS

Only names were retained in shared notes. No values from the literal are reproduced
or supplied as server responses. These names point to connection/retry/heartbeat
configuration; they do not supply player profiles, career progression or save data.
Failure of strict JSON parsing must not be confused with failure of the game's
JSON-like parser, whose complete grammar has not been recovered.

The full reviewed conversion routine 0x1cf1f50 returns entry+8 immediately when a
cached node exists. Otherwise it allocates the node and calls the text parser
0x1cf5840 on the registered entry text at 0x1cf2075. It then accesses the three
configuration buffers in this order:

| Stage | Accessor call | Follow-up parser call | Stored source hash |
| --- | --- | --- | --- |
| Buffer +0x38 | 0x1cf2137 to 0x1cf27b0 | 0x1cf21ae | entry+0x20 |
| Buffer +0x40 | 0x1cf2269 to 0x1cf2550 | 0x1cf22e0 | entry+0x24 |
| Buffer +0x48 | 0x1cf23b3 to 0x1cf26c0 | 0x1cf242c | entry+0x28 |

Each follow-up uses the same destination node at entry+8, with hash/nonempty
conditions and error recording around the parser call. The routine finally returns
that node at 0x1cf246a. This confirms sequential parsing of multiple sources, but
is not proof of overwrite/merge precedence for duplicate properties. It does not
establish where all three source buffers are populated or how they map to server,
local or cached configuration. Those remain separate evidence gates.

This investigation narrows the built-in session settings to connection management.
The next server-schema work should return to the nested login consumers and trace
source-buffer population and actual profile/career requests. A timing configuration
alone cannot justify a successful-login or MyCAREER fixture.
