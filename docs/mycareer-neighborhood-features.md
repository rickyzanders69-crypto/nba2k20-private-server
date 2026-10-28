# MyCAREER and Neighborhood completion checklist

Current scope: the user's private-server MyCAREER and Neighborhood flow. This
does not claim restoration of unrelated MyTEAM, MyLEAGUE or every online mode.
This checklist summarizes current status; dated investigation notes elsewhere
retain their historical observations and can describe an earlier failure.

| Requirement | Current evidence | Remaining completion gate |
| --- | --- | --- |
| Login and reconnect | Native login and profile sync have worked; current backend is loopback only | Reconnect under world-session load and repeated restart |
| Names and profile storage | Local name validation and validated profile uploads implemented | New-player and existing-player regression across supported builds |
| Create, skip intro, choose rookie team | Native Finisher creation, skip and team selection reached Rockets career | All legal build combinations, independent IDs, restart and retry checks |
| Every build reusable | Edit Build worked; takeover picture is not an access restriction | Remove single-test registration/checkout bindings; validate per-build caps |
| Attribute prices | 100 VC per point accepted natively | Verify across all supported careers and builds |
| Attribute purchases | 14 native receipts, 31,900 VC debited; user reported saved upgrades | Complete native level comparison after restart; generalized career adapter |
| Full stat upgrade allowance at creation | Build-specific cap calculation researched | Native allowance update and durable save/reload; preserve legal caps |
| Full badge potential at creation | Build-specific budget calculation researched | Category mapping, earned-versus-allocated handling, native application and persistence |
| Badge allocation and reallocation | Not restored or verified | Eligibility, point accounting, allocation, retry and reload |
| Remove padlock graphic everywhere | Runtime suppression implemented; file list and takeover selection visually verified; other icons preserved | Career attribute/HUD visual checks and automatic reapply in client launcher; see cosmetic-padlock.md |
| 100,000 VC per completed NBA game | Reward policy and deduplicated ledger exist | Native completed-game adapter; legitimate completion, one payout, restart/retry checks |
| Neighborhood discovery | Typed diagnostic reply accepted; adding Comms endpoint field caused actual local TCP connection attempts | Actual world directory, identity/membership, expiry and usable host/relay |
| Peer transport | Active PC Comms handshake, match bootstrap and incremental sync verified; established idle reads corrected; latest attempt remained connected beyond 387 messages | Sustained liveness, disconnect recovery and production host lifecycle |
| World hello and acknowledgment | Native player HELLO validated; client pending request cleared and connection advanced to state 2 after receipt | Multi-client ownership, resync and replay lifecycle |
| Spawn into Neighborhood | User confirmed Neighborhood loaded on October 28 with the initial-player reply and idle-stream correction | Repeated entry/exit/reload, server authority and full world configuration |
| Walk locally | User confirmed movement in loaded Neighborhood on October 28 | Repeated entry, normal exit and reload; authoritative movement remains unimplemented |
| See other players | Not implemented | Object creation/update/destruction, ordering, resync and two independent clients |
| Enter and leave courts/games | Not implemented | Court objects, slots, joining, teams, start/end lifecycle and disconnect recovery |
| Neighborhood interactions | Not implemented | Inventory, appearance/equipment and each required interaction's native contract |
| Save integrity and return to career | Existing profile/attribute persistence implemented | World exit, career hub return, gameplay progress and restart without loss |

## Dependency order

1. Finish hello request semantics and world-object bootstrap contracts.
2. Implement a real single-client directory/transport/world session together.
   Do not advertise an unimplemented endpoint as a working world host.
3. Verify spawn, movement, normal exit, reconnect and save/reload on one client.
4. Add and verify a second independent client, movement and departure.
5. Implement court participation, games and durable completion/rewards.
6. Generalize creation/checkout to every legal build, then complete creation-time
   stat/badge allowance and the cosmetic takeover graphic request.
7. Exercise interactions against the same identity, inventory and persistence
   contracts, followed by the complete regression flow below.

Research on later items can proceed without changing live saves, but an offline
codec test does not pass an in-game acceptance gate.

## End-to-end acceptance

Build player -> skip intro -> choose NBA team -> enter career -> allocate full
legal stat/badge potential -> purchase attributes at 100 VC per point -> enter
Neighborhood -> move and see another player -> join and finish a supported game
-> return normally -> reload after process restart with all state intact.

Separately complete an NBA career game and verify exactly one 100,000-VC reward,
including duplicate completion/reconnect attempts. A test grant is not a game
reward. Do not mark every build supported from one Finisher test.

Current verification: 191 repository tests pass; isolated native-code tests
verify address decoding, reply validation branches, envelope construction,
object-request serialization, acknowledgment correlation, relay admission and
relay data receive validation, object-packet dispatch, world archive structure
outer player archive field reading, native nested inflation, schema fingerprints
and authenticated snapshot receipt over a local diagnostic socket. Local Neighborhood entry and walking are now user-confirmed on one client.
Shared authoritative world simulation, courts and interactions remain unimplemented. The active session's relay wrapper
uses Match+20's Comms stream, rather than the separately tested UDP Connect.
Discovery string 62D10724 feeds Match+98 and Blocking_ConnectToComms. Omitting
that string prevented stream creation. Adding the local endpoint produced TCP
attempts, but strict RFC key decoding rejected the native handshake. Recorded
metadata from 100 attempts measured a 31-character unpadded key. Earlier
interpretation of the native encoder input bound as encoded output size was
incorrect. An explicit compatibility exception for the measured size/alphabet
is now implemented. A fresh native attempt completed one upgrade and sent 30
messages (872 bytes each), then timed out with 727e66ac because no application
reply/world initialization is implemented. Authenticated player-HELLO validation
is now available on the stream path, with one private in-memory snapshot and
no fabricated world ACK. The native first application message is B4C5329D,
SyncMatchDataWithServerWebSocket, containing a raw fieldlist. A local match-sync
reply adapter checks the assigned match and trusted login user. Its header's
Match+68 context word is not treated as a verified login machine identity;
that initial assumption rejected native requests. Live bootstrap reply acceptance is now verified: omitting the routing URI
from the stream reply lets the client apply the assigned IDs and reach ACTIVE.
The subsequent incremental sync omits unchanged user fields; a session-bound
adapter now accepts that omission only after validated registration and with
the assigned match and machine context. A live attempt received the incremental reply without the previous identity
rejection. Another application message was rejected and the connection closed;
bounded type/validation diagnostics are now available for that next blocker. Changing MATCHING to PLAYING
alone was accepted but did not resolve IN_PROGRESS. No movement, court or world
initialization claim follows from these transport tests.


October 28 player-message follow-up: a live 2,234-byte HELLO carries the
corrected player wire signature 92C3EE4D. Its player archive occupies a
2,048-byte zero-filled capacity; 1,094 bytes contain the observed archive.
The decoder now accepts only that explicit HELLO padding capacity and rejects
nonzero trailing bytes. Offline replay validates the trusted user/object IDs,
159 present fields, nine nonempty nested streams and 96 metadata bytes.
An optional Comms receipt is gated on registered match ownership and validated
player data. The live server accepted one snapshot, sent one receipt and
rejected no messages. The client still closed the stream; client receipt
consumption and authoritative world initialization remain unverified. No authoritative world spawn or
playable Neighborhood follows from accepting this receipt.


October 28 receipt-state verification: read-only observation of a native entry
attempt showed an empty pending HELLO list, connection state 2, ACTIVE session
and loading advancing to state 7 before disconnect. This confirms receipt
consumption, not successful world initialization. The optional initial-player
reply now sends the authenticated snapshot through OBJECT_DATA without changing
its fields, object identity or revision. A live attempt sent one player object;
application of that object by the client remains unverified.

The Comms listener also retained its three-second handshake read timeout after
upgrade, incorrectly making idle/partial established frames terminal. Established
reads now poll through timeouts while preserving partial bytes, bounded by the
listener lifetime and explicit shutdown. A real socket regression delays a
partial ping beyond three seconds and verifies a correct pong. Native behavior
with this timeout correction is the next active test.


Latest native acceptance: after the idle-read correction and initial-player
reply, the user confirmed “Neighborhood loaded; I can move.” The listener
remained open through at least 387 messages with no closed connections. New
application types 8C9E1CCE, ED71349E and 68DDF2FE are observed but not implemented;
the diagnostic still counts these unsupported non-HELLO types as rejected.
This establishes local entry/movement only, not multiplayer or court/gameplay
restoration. The active harness is still a bounded 15-minute loopback test,
not a production server lifecycle. No save was deleted or replaced.


Neighborhood movement follow-up: packet 8C9E1CCE has a 14-byte body containing
three signed 16-bit coordinates, a quantized heading byte, a 32-bit opaque state
code, a 16-bit auxiliary code and packed flags. Isolated execution of native
sender instructions reproduced three synthetic layouts, including signed
coordinate boundaries. The server now retains one latest movement sample only
after match registration and validated player HELLO, checks the assigned machine,
and clears private movement state on expiry/close. It does not yet rebroadcast
movement, validate physical simulation or synchronize independent clients.
Other framed message types are counted as unsupported instead of being passed
to the HELLO decoder and misclassified as corrupt player messages. Live movement
acceptance is verified: the resumed test accepted at least 244 updates with
zero closed connections and no transport error. One changed repeated HELLO
was rejected by the single-held-snapshot rule; revision-aware updates remain
to implement. Unsupported packets included ED71349E, 68DDF2FE and B18F14CE.
Courts, interactions and independent-client replication remain unfinished.


Repeated HELLO handling now compares the validated canonical player archive,
not the entire request envelope. A changed request ID or connection metadata
with an identical archive is a duplicate; a newer revision for the same owned
object replaces only the in-memory latest snapshot. Rollbacks, different object
IDs and conflicting archives at an equal revision are rejected. These cases
pass regression tests; live revised-snapshot acceptance is pending. This does
not implement generic interaction messages or persist remote world state.


Reconnect follow-up: the captured changed HELLO used the same object, request
and revision but arrived after a stream disconnect. It was incorrectly compared
against the previous stream's retained archive. Successful stream upgrades and
stream exit now clear player/movement state and reset match registration; a new
stream must register before movement/receipts are accepted. Same-stream stale
or conflicting revision checks remain intact. Regression tests pass; the next
live test includes reconnect and a single shop entry without purchase.

The captured ED71349E user packet contains a bounded fieldlist at payload +12,
with bytes field 970E50DF and message identifier B18F14CE = CDBD175E (USERDATA).
The independent 68DDF2FE packet identifier resolves to UPDATE. Inner userdata
semantics and shop operations remain unimplemented; these packets must not be
reported as successful shop transactions merely because their framing parses.


Live reconnect/interaction follow-up: v23 accepted one initial player snapshot
and at least 86 movement updates with zero rejected messages and zero closed
connections during the attempted Rec entry. This attempt did not exercise a
second stream, so cross-stream refresh acceptance remains regression-tested,
not yet confirmed by a deliberate reconnect test.

The user attempted The Rec, which reported “unable to reach server.” The
captured B18F14CE packet has a 20-byte body prefix (two qwords and a big-endian
fieldlist length), followed by a valid fieldlist at envelope offset 36. Its
68B693B2 identifier is 99B10EC2, independently resolved in the pinned native
image to PROAM_WALKON. This is an unimplemented Rec command routed through the
existing Neighborhood stream, not a shop request or a new failed WebSocket
handshake. Rec lobby/matchmaking, teams, host allocation, game simulation and
completion remain unimplemented. No fabricated successful lobby reply was sent.


Rec backend implementation (October 28): server/world/rec_lobby.py validates the
captured B18F14CE command envelope, exact big-endian length, zero context,
registered machine, COMMAND subtype and PROAM_WALKON activity. The trusted login
identity is supplied by the owning Comms session, never by request data. Offline
replay of the captured request passed; the 24-byte receipt preserves its full
request ID. The optional live Comms adapter requires a validated player snapshot
and match registration, reserves an actual queue place, then sends receipt only.

The in-memory queue provides unique reservations, idempotent joins, bounded
lobby counts, balanced five-player teams, ten-player readiness, connection-owned
leases, expiry and disconnect release. A different connection cannot release or
refresh another connection's reservation. Ten players yield ready-for-host,
not a game-start result. Regression coverage includes capacity, concurrency,
ownership, expiry and native command framing; 189 tests pass.

The v24 backed-up live test enables this receipt adapter. Native Rec room
loading, host allocation, world objects, full matchmaking progression, game
simulation and durable completion remain unfinished. No native lobby/session
success fields are fabricated. Queue state is temporary and does not modify
career saves or VC. A deliberate in-game entry test is pending.


Rec receipt live result: the v24 attempt reserved one player and sent one
correlated receipt with zero rejected messages and zero closed Neighborhood
connections. The user still received “unable to connect to server” and returned
to Neighborhood. A second attempt reserved/receipted idempotently; the read-only
observer continued to show only the connected Neighborhood activity, not a Rec
activity. Receipt transmission is established; native Rec room entry is not.
The waiting reservation expired normally without claiming game start.

The next native boundary is CHANGE_SERVER (D0DAFC9F), connection subtype
B0BF29B0. server/world/rec_handoff.py implements its bounded loopback header.
Isolated native HandleChangeServerPacket execution consumed output from the
actual repository encoder in three synthetic full-qword match cases, confirming
match ID, Rec activity, matchmaking/platform identifiers, region and Comms URI
in the connection configuration. Helper imports and the final connection
callback were modeled; no native connection was made by this verification.

The handoff codec is not connected to the live receipt path: a real dedicated
Rec endpoint, matching discovery identity, native lobby world initialization
and host lifecycle are still required. Sending an unallocated endpoint would
not implement those requirements. The user returned to the main menu normally;
the v24 test was stopped, routing restoration verified and save backup verified.
No additional unchanged Rec retry is pending. Full repository suite: 191 pass.
