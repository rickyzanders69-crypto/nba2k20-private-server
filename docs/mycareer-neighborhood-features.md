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
| Peer transport | UDP admission verified in isolation; active PC session instead uses Comms WebSocket mode; bounded local WebSocket listener added | Verify native upgrade, application messages, liveness/disconnect and world hosting |
| World hello and acknowledgment | Hello decoder and ACK encoder verified against isolated native code | Connect to verified transport and implement hello semantics |
| Spawn into Neighborhood | Packet framing, world archive and 159-field outer player archive implemented; nested data bounded unpacking added | Inner appearance schemas, valid world configuration, authoritative ownership and live initialization |
| Walk and see other players | Not implemented | Object creation/update/destruction, ordering, resync and two independent clients |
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

Current verification: 168 repository tests pass; isolated native-code tests
verify address decoding, reply validation branches, envelope construction,
object-request serialization, acknowledgment correlation, relay admission and
relay data receive validation, object-packet dispatch, world archive structure
outer player archive field reading, native nested inflation, schema fingerprints
and authenticated snapshot receipt over a local diagnostic socket. Neighborhood is
still unimplemented as a live playable world. The active session's relay wrapper
uses Match+20's Comms stream, rather than the separately tested UDP Connect.
Discovery string 62D10724 feeds Match+98 and Blocking_ConnectToComms. Omitting
that string prevented stream creation. Adding the local endpoint produced TCP
attempts, but the first strict RFC handshake rejected the native client's
256-byte base64url nonce. An explicitly bounded compatibility exception is now
implemented; native acceptance remains pending. Changing MATCHING to PLAYING
alone was accepted but did not resolve IN_PROGRESS. No movement, court or world
initialization claim follows from these transport tests.
