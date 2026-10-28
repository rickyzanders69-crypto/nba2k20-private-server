# Neighborhood entry investigation

## Status, October 26

Not implemented. The existing loopback server handles login, local profile sync,
controlled career registration and attribute checkout. It does not yet host
Neighborhood world discovery, the world transport or replicated player objects.

The existing Finisher career can load the outdoor scene, then displays
connection error `727e66ac`. Dismissing it returns normally to the main menu.
The login session remains healthy and profile uploads continue. Loading a scene
is not proof of a working world connection or multiplayer.

## Read-only native observations

Supported build hash is recorded in static-analysis.md. No debugger was attached
and no world state, connection state, save bytes or executable bytes were patched.

The loaded world is reachable from manager RVA 59DB2A8, slot +900. Its vtable is
2951AA8. In the error screen the mode is 1, world state 11, extension state 0.
Its transport (+60, vtable 27BD310) currently has no connection-list nodes at
+3D8/+3E0. This snapshot does not prove no connection was attempted earlier;
a bounded read-only transition trace is needed to distinguish that.

The generic error appears at multiple native world/menu sites, including
15E9A18. Their predicates are not sufficient to infer a missing service ID.
In particular vtable +2E0 resolves to 15A0360 -> FFC920, a playing-state predicate,
not a transport-error getter. Do not clear it to hide the error.

Entry state update 15FF240 -> 15FF050 checks server-search information through
vtable +430 (FDAA70), prepares search values through +438 (FDAB50), and can call
1552BC0 to initialize the world connection. That then calls transport +68.
Mode-dependent search configuration IDs include 94014F9A, 89870B37, 082CC45E,
FCA78EBB and 3AA4CDDD; their semantic names and required values remain unverified.
FDAB50 identifies itself as TK_WORLD::SESSION::GetServerSearchValues and builds
location/search metadata. Do not invent endpoints or authorization fields.

The world transport's Connect implementation F754A0 creates a connection record,
then calls VCONLINE_SESSION initialization 1F0AE60. World packet diagnostics name
SendHello, request acknowledgments, object data/update lists, server errors,
change-server and disconnect handling. These are separate dependencies after
service discovery, not capabilities supplied by the current HTTP backend.

## Next verification boundaries

1. Observe one complete entry attempt without a debugger; record only mode/state
   transitions and connection-node state enums, without tokens or player data.
2. Identify the exact discovery request and native response contract, including
   endpoint, session and player initialization requirements.
3. Implement and test a single-client local world handshake and movement before
   claiming entry restored. Add reconnect and normal return-to-career checks.
4. Validate two independent clients seeing each other's movement and departure,
   then court participation, game lifecycle, durable rewards and save/reload.

The max-stat allowance, badge potential and cosmetic padlock work remain separate
pending requirements; see full-player-potential.md.

The first bounded retry trace recorded mode 1, state 1 with no connection nodes,
then state 3 with one connection node in state 1. Thus a world connection is
actually initiated; the earlier empty-list snapshot was post-attempt and must
not be interpreted as proof that initiation never happened. The initial trace
expired before retaining the final transition. A second trace records only the
connection node's state and VCONLINE_SESSION result field +1D8, whose first-error
assignment is verified at 1F0BE30. It does not capture connection credentials.

## Discovery probe implemented

The loaded Neighborhood service-prefix getter 1586860 retrieves a bounded string
into world +2090 through configuration key 4DC192DE. Read-only inspection found
`WORLD`. Native match synchronization 1F2ED00 appends `:SEARCH` for a client search
and hashes the result in 1F2F120 before looking up the service. Thus the discovery
service ID is CRC32(`WORLD:SEARCH`) = A7CFB52A. The native code also names
`:CREATE`, `:UPDATE` and `:INTERLOCKED_UPDATE`; those operations are not advertised.

Opt-in `--neighborhood-probe` requires `--profile-store` and adds only
`/research/world-search-probe` to login and renewal catalogs. It deliberately
returns 0BADC0DE, never SUCCESS or an invented match/world endpoint. It bounds
requests to 64 KiB and retains field IDs, types and record count only (up to128
field descriptors), with no values, headers, query strings or raw bodies.
Health reports `neighborhood.implemented=false` and `last_search_shape`.
This is a request-contract probe, not world hosting or matchmaking support.
Three new tests cover opt-in catalogs, negative responses, bounded requests,
shape-only retention and no profile upload mutation. Full suite: 122 passed.
Native discovery routing was confirmed on October 26: four WORLD:SEARCH requests
reached the probe. The parsed request contains 26 records. The sanitized field
IDs and types are retained in world-search-request-shape.json; no field values
or player credentials are retained there. This confirms discovery routing only.

The long state trace captured connection state 1 -> 9 and world states
1 -> 3 -> 7 -> 9 -> 10 -> 11. The observed session result was zero until cleanup,
then SUCCESS. Native update 106BE8C decrements connection +94; expiration sets
connection state 9 at 106BF3C and explicitly closes it with SUCCESS at 106BF52.
That SUCCESS is cleanup, not successful Neighborhood connection. The original
connection wait did not produce the connected status required at 106BE12.

## Native reply validation findings

Read-only inspection of ValidateServerReply (1F307B0 and its subsequent chunks)
shows that a successful reply requires more than a match ID. The uncompressed
path reads nonzero MATCH_ID (D4C0767A), MATCH_VERSION (1780EC1F), and MACHINE_ID
(C56500F9), plus role/state identifiers whose semantics are still unverified.
It validates a machine ID list (92CD7D5B), machine address list (D404BE52),
per-machine user counts (8C9EF2CF), and user ID list (3A60FE52). Machine IDs must
be nonzero and include the returned machine ID; user counts and list lengths
must agree. Optional machine/user data arrays also have count checks.

The address field 6CD5D4F9 is specifically accessed through
VCFIELDLIST_READ_ONLY::GetVCNetworkAddress at 1CEDAA0, not the unsigned-integer
accessor. Both it and the address-list accessor 1CEDBD0 require native field
type 0F. The element accessor 1CEAA70 reads eight-byte address elements. This
establishes the native type and element width. An integer field
with the same apparent eight bytes is not sufficient.

Further decoder inspection establishes wire marker 320B919B, with separate
big-endian 32/16/16-bit components. The new offline address codec and metadata
inspector support this format; the live probe response remains negative.
CRC checks against image strings identify 6CD5D4F9 as RELAY_SERVER_ADDRESS,
1A236EC5 as MATCHING, and ECBCCDF8 as PLAYING. The semantic role of the two
address words and the other accepted state identifiers remains unresolved.

The uncompressed successful-reply path also requires AE6EEA84 to contain exactly
16 bytes and A2026379 to have a nonzero low dword. Omitting this blob fails with
5E258B00; these are not optional on that path. Their exact transport semantics
are not established, so no production keys are invented or logged.

An independent Unicorn run of the copied ValidateServerReply code accepted a
synthetic single-member model and rejected seven deliberate defects: missing
match ID, missing/short 16-byte blob, zero relay address, own machine missing
from the membership list, incorrect user total and zero user ID. Field getters,
memory helpers and logging were modeled using synthetic data, so this is a
validation-branch check, not execution of the complete wire parser, encryption,
relay handshake, world initialization or native gameplay. The address decoder
was separately executed with four synthetic byte-order cases. No debugger,
remote function call or game-memory write was used for these checks.

Peer connectivity Update (1F33A40) compares match component +68 and +70 and
selects UpdateAsLeader (1F340E0) when equal, or UpdateAsClient (1F33AE0) otherwise.
ProcessServerResult selects the lowest machine ID in its member list as leader
at 1F2D8D4..1F2DA85. This proves a transport leader-election path, but does not
prove that the retail client supplies an authoritative Neighborhood world host.

The client contains peer-connectivity components, but that does not establish
that Neighborhood can operate as a client-hosted world. Hosting role, endpoint
serialization, world initialization and subsequent handshake remain unresolved.
No successful discovery reply or world handshake has been implemented. The
negative probe remains explicit about that limitation and does not mutate VC
or attribute upgrades.

Validation after the address-codec change: 124 repository tests passed. No
additional unchanged live entry retry was requested.

## Post-discovery world-message boundary

SendHello at 1038EB0 delegates to 1038FC0. That builds player/location metadata,
serializes it and queues a HELLO (CRC C1446436) request. The queue registration
call also uses 4CC2C3A9; that bookkeeping value must not be mistaken for the
outgoing packet type. HandleRequestAckPacket dispatches packet type
C2FF842B and marks a matching pending request acknowledged. Object data/update
handlers are separate dispatch branches; a transport leader does not replace
those application-level handlers.

Queued outgoing packet blobs use field A3970418. VCONLINE_SESSION send routine
1F0D8D0 strips their first dword into a 16-byte message envelope: little-endian
total length at +0, packet type at +4, and sender machine ID at +8. Payload
begins at +16. The routine passes that envelope to its transport component;
this is not evidence that raw UDP carries the envelope unencrypted. Incoming
decoded messages accumulate under 83DB2F40 before world packet dispatch.
The bounded world_message_fixture.py inspector reports framing metadata only.
It must not be used to parse ciphertext or fabricate acknowledgment success.
Three synthetic headers, including a length crossing the low 16-bit boundary,
matched isolated execution of the native header-building instructions in
Unicorn. Seven focused envelope/address/discovery tests passed.

The October 26 discovery harness expired normally and verified restoration of
its URL and cache pointers. A fresh 14-file save/settings backup was verified
before restarting the tested backend. Neighborhood remains a negative probe;
login, profile and attribute services have not been replaced with world stubs.
The restarted backend subsequently received a login request; the native security
error returned to zero and its session key became present. No new Neighborhood
success is implied by that login observation.

## Request acknowledgment component

server/world/request_ack.py implements the decoded REQUEST_ACK response format.
Native handler FE33D0 reads the payload qword, calls 16CFB80, then compares its
result with pending request +10. The import thunk resolves to
api-ms-win-crt-utility-l1-1-0!_byteswap_uint64 at IAT RVA 2054CC8. Thus the payload
request ID is big-endian, although the surrounding VCONLINE message header is
little-endian. The handler marks matching request +34 as acknowledged; it does
not initialize the world or create its player objects.

An isolated execution of the native handler with two synthetic pending requests
verified three cases: either matching ID marks only its request, and an unknown
ID marks neither. Only the imported byte-swap helper was modeled. The code
snapshot was read-only and all pending state existed solely inside Unicorn.
The live negative discovery probe is not wired to send these acknowledgments.

The full 128-test suite passes after adding this component and fixing a Windows
HTTP rejection race exposed during verification. For requests already inside
the global one-MiB limit but over a route's smaller limit, the server sends 413
first and then discards bounded chunks for at most 250 ms. This prevents unread
body data from routinely resetting the connection before the error is received,
without waiting indefinitely for a body that a header-only client never sends.
Rejected data is not interpreted, retained or allowed to update probe metadata.

Next implementation boundary: recover and handle the actual HELLO request
wrapper and its correlation ID, establish the peer transport session, then
initialize the local player's authoritative world objects. ACK framing alone
does not satisfy those requirements and is not a playable Neighborhood.

## Hello object-request decoder

server/world/hello.py decodes the plain HELLO envelope and its 26-byte
object-request header. Native UpdateObjectSerialization at 1075CFC..1075D56
constructs this header: big-endian request ID (8), target object ID (8), object
type (4), object version (4), payload length (2), then the payload. The request
ID stored in the queue is already byte-swapped by AddPendingRequest at F61B24;
the serializer's two additional swaps cancel. Packet type comes from request
+60 (set to HELLO for SendHello), separate from target object type at header +10.

Three synthetic cases, including all-zero and maximum-width fields, matched
isolated execution of the native serializer. Only native byte-swap imports and
two synthetic object's ID/version getters were modeled. The decoder rejects
wrong packet types, inconsistent envelope/payload lengths, truncation and extra
bytes. Returned objects suppress automatic field repr; explicit metadata omits
identifiers and payload contents. Hello-to-ACK tests preserve the full request
ID across the mixed-endian formats. All 131 repository tests pass.

This is not yet a semantic HELLO handler or authoritative player initializer.
The payload remains opaque and no live discovery success, peer connection or
world spawn is claimed. See mycareer-neighborhood-features.md for the complete
requested-feature checklist and current acceptance boundaries.

## Relay admission implementation, October 27

The active non-LAN transport vtable resolves to VCONLINE_RELAY, rather than a
direct socket carrying the decoded world envelope. Connect at RVA 1F377B0
constructs a 32-byte admission request and waits for a 20-byte response before
application messages can be sent. The request is big-endian: packed header,
session word, 16-byte credential and match ID. The packed header contains a
three-bit packet type, two flag bits, eleven-bit total size and sixteen-bit
channel. Admission request type is zero, size 32, flags zero.

The response validator at 1F37CA4..1F37FE8 checks size 20, type one, matching
channel, zero flags and matching match ID. Its status word at offset eight must
be zero. The second word's meaning is not established; the initial Connect
validation does not inspect it. Do not infer that later transport packets can
ignore it.

server/world/relay_admission.py implements this exchange with exact local
credential matching. server/world/relay_listener.py provides a loopback-only
UDP admission listener with bounded input; it does not advertise discovery,
forward gameplay, send HELLO acknowledgments or initialize world objects.
Credentials and listener lifetime belong to the caller. Failed admission is
silent and does not change any save or currency state.

An isolated execution of the copied native response validation accepted the
encoded reply and rejected seven defects: short datagram, wrong type, channel,
embedded size, flags, match ID and nonzero status. All execution was in Unicorn,
using synthetic data; the game process was only read. Socket tests separately
exercise a real local UDP exchange, duplicate valid admission and rejection of
oversized and wrong-token packets. This listener is not yet connected to the
game's live discovery route: playable Neighborhood still requires later relay
transport handling and authoritative world/player initialization.

server/world/relay_packet.py now handles the eight-byte relay data wrapper for
packet kinds three and four, with a maximum complete datagram size of 2047.
The first word is big-endian: kind in bits 29..31, flags in bits 27..28, total
size in bits 16..26 and channel in bits 0..15. The second word remains opaque.
Native Broadcast sets flags two or three, but the receiving client's relay
handler requires zero flags. A relay must not simply echo a client datagram
unchanged. ReceivePacket at 1F384F9..1F38628 checks size, channel and zero flags,
then delivers the payload after the eight-byte wrapper for kinds three/four.
Eleven isolated native cases verified both delivery kinds, all flag values,
short/incorrect size and wrong channel. Tests also pass a complete HELLO through
this relay wrapper into the existing decoded world-message parser. No forwarding,
reliable delivery or authoritative world behavior is implied by these checks.

## Initial object delivery boundary, October 27

server/world/object_packet.py now encodes/decodes the two distinct native object
messages. OBJECT_DATA (7C24729C) has a big-endian object ID, type ID and 32-bit
serialized-payload length (16-byte header). OBJECT_UPDATE (3F54AE01) instead has
a 16-bit length (14-byte header). Both sit inside the existing little-endian
16-byte VCONLINE envelope. The full-object implementation's one-MiB limit is a
local resource policy; the update limit follows its native 16-bit field.

HandleObjectDataPacket at FE2CF0 uses factory 15D71E0, while
HandleObjectUpdatePacket at FE3120 uses factory 15D8340. Both byte-swap fields,
pass the inner payload pointer/length and object ID to their separate callbacks,
and reject an unknown factory type by not applying it. An isolated execution of
these native dispatch paths matched six synthetic packets, including empty and
257-byte payloads. Byte-swap imports, factory allocation and final callbacks
were modeled; native object deserialization was not. The relay-to-object codec
integration is separately tested without a game-memory write.

Factory and image-string CRC inspection identify the world object as
7594419F (TKWORLD_SERVEROBJECT_WORLD) and player as 2C5D2702
(TKWORLD_SERVEROBJECT_PLAYER). The player's allocation is 2170 bytes and its
constructor is F59BC0. These are native object types, not serialized field-list
schemas and not a reason to send a zero-filled allocation as player data.

Full-object callback FE36C0 queues a deserialization job under server +288. The
application path at 10756A9 looks up the object ID through virtual +110, then
copies a successfully deserialized object through its virtual +150 when an
existing object is present. Consequently a packet acknowledgment cannot stand
in for successful deserialization and correct identity/version application.
Inner world/player archive schemas, dependencies, ownership and initialization
callbacks still need implementation before the live directory advertises entry.

## World archive structure, October 27

server/world/world_archive.py adds the inner WORLD archive structure, without
inventing initialization values. The shared archive reader 3D9E30 reads two
64-bit words using 1D52140 before calling presence reader virtual +198 and field
reader +1A0. The first word becomes object +40 (object ID), the second +48; its
semantic role remains unnamed (`secondary_id`), and it must not be equated with
the separate 32-bit version getter at virtual +108.

WORLD presence reader 1573840 reads thirteen one-bit flags, MSB first in the
standard network archive configuration. Serializer 3DB8FB..3DB91D pads the flag
stream to a byte boundary before writing field values. Field reader 1571B20
consumes present fields in order, with raw widths 4,2,2,4,4,4,4,4,4,1,variable,8,4.
The variable field reads a raw little-endian 32-bit length and then bytes into a
128-byte inline buffer. The server codec rejects larger lengths before any use.
Numeric field slots remain unnamed because their gameplay meanings and valid
initial values have not been recovered.

Four independent Unicorn cases ran the copied native presence reader, actual
cached-bit reader and world field routine with empty, complete, sparse and
128-byte-buffer inputs. The underlying raw-stream copy and memory clearing were
modeled; all thirteen native flags, field destinations and consumed sizes matched
the encoder. The common identity setter widths were separately inspected, not
validated through a complete native archive-constructor run. This is structural
verification, not a native world spawn or proof of initialization semantics.

Player archive investigation identifies a substantially larger presence map and
separate field reader at F868E0. ProcessPlayerServerObject at 102B700 compares the
player object's +A0 qword with the local player's user identity before binding an
existing player. A blank player object cannot satisfy this identity/appearance
contract. Player archive support and the remaining world configuration values
are still pending; the structural world codec is not connected to live discovery.

## Player archive structure and nested boundaries, October 27

server/world/player_archive.py preserves the complete outer player archive:
two big-endian qwords, 159 presence bits with one zero padding bit, then the
present fields in native order. The presence reader has 125 static bit-reader
calls, but two loops expand to five and thirty-one fields: 159 actual flags.
Counting static call instructions as field count would misalign the archive.
The first 91 fields are scalar byte sequences; later fields include inline
byte/wide-character buffers, five nested blocks, six qwords, thirty-one nested
slots, additional buffers/scalars and a final 256-byte inline buffer. Nested
bytes are retained exactly; structural decoding is not inner-schema validation.

The isolated native presence reader F89950, bit reader 1D52140 and complete
field reader F868E0 passed 165 synthetic cases: empty, all-present with empty
nested data, all 159 individual slots, and four inline-buffer boundaries.
The raw stream reads and memory clearing were modeled; byte consumption and
presence destinations were checked. Nonempty nested deserialization and actual
player initialization were not executed in this verification.

server/world/player_nested.py adds bounded zlib unpacking for all 37 nested
slots. Helper 1D4E310 delegates to 1D4E770 for nonoverlapping buffers, calls
inflateInit2 with the observed zlib 1.2.6 ABI/version and the caller's windowBits
argument (zero here), then runs inflate to stream end. Observed output capacities
are 60/F50/280/1F68/2A0 hex for slots 94..98, 230 hex for slots 106..136 and
70 hex for slot 139. These are capacity bounds, not evidence for valid field
values. Zero-length nested fields follow the native skip path.

Tests cover capacity boundaries, corrupt/truncated streams, trailing data,
multiple streams, unsupported wrappers and expansion limits. Unlike the outer
player reader verification, nested unpacking has not yet been run against the
complete native inflate helper. Successful unpacking also does not validate the
inner schemas or their identity/appearance relationships. The game has since
closed; no new game process, live discovery response or save mutation was made
for these components.

## Player snapshot source and integrated transport probe, October 27

SendHello at 1038FC0 queues the local player object together with separately
serialized connection metadata. UpdateObjectSerialization at 1075BB7..1075C90
wraps the serialized player bytes in field 9B661ED7 and the separate metadata in
214B1E0A, then serializes that container as the object-request payload. This is
evidence that HELLO carries a client-supplied player snapshot; a server should
not invent a replacement blank character. An actual live HELLO capture has not
yet been obtained, so complete native container-parser interoperability remains
an acceptance gate.

server/world/player_hello.py now reads that two-byte-field container, decodes
the outer player archive, requires consistent outer/inner object IDs and checks
the first scalar qword against a caller-supplied authenticated user ID. That
identity comes from server session context, not a request claim. Nested player
blocks are unpacked within their per-slot capacities; metadata and decoded
player values are excluded from automatic repr and diagnostic output. Tests
reject cross-user/object identities, duplicates, unexpected fields, invalid
references and corrupt/oversized nested data. Inner appearance semantics remain
unverified even when the container and zlib stream are structurally valid.

A new isolated execution of the complete native zlib helper 1D4E770 verified
four valid streams and three rejection cases against the Python-generated zlib
format. Native inflate, its stack-backed workspace allocator and stream logic
ran in Unicorn; stack probing and memory copy/clear helpers were modeled. No
game function was called. This supersedes the earlier missing native-inflate
verification gate, without claiming full nested appearance conversion.

server/world/player_hello_probe.py connects admission, relay framing and player
HELLO decoding over a loopback-only UDP socket. It binds accepted packets to
the admitted source endpoint, channel, session word, user and machine identity,
retains at most one private snapshot in memory, counts exact duplicates, rejects
conflicting replacement snapshots and clears private state on expiry/close.
Its diagnostic lifetime is bounded to at most fifteen minutes. It deliberately
sends no application ACK or world/object success and is not advertised by the
live discovery route. A real socket test verifies admission, private snapshot
receipt and duplicate handling; negative tests cover unauthenticated endpoints,
header/identity defects and expiry. This is integrated synthetic transport
verification, not a successful native game connection or Neighborhood spawn.

Before reopening the client for code inspection, a fresh fourteen-file backup
was verified (20261027-125228). The prior runtime-only padlock artwork suppression
was reapplied to the new process with its guarded backup/readback checks; no
disk executable or save fields were changed. The MyCAREER backend has not been
restarted with a fabricated playable-world response.


### Schema signature versus object revision (October 27)

The HELLO request's 32-bit object version is a **schema fingerprint**, not the
mutable object revision. Independent execution of the supported executable's
player/world schema builders and native CRC helper yields wire signatures
player `92C3EE4D` and world `A40308A3`. The October 28 correction uses the
function's complemented return value; the earlier `6D3C11B2` / `5BFCF75C`
values were intermediate CRC accumulators and rejected the live player HELLO. The authenticated player-snapshot decoder now rejects
other player schemas. These constants apply only to the pinned executable.

The second 64-bit word in each native object archive is a monotonic revision.
The native serializer increments it on changes; pending requests compare it
separately from acknowledgment receipt. Existing `secondary_id` storage and
`object_version` names remain compatible, with explicit `revision` and
`schema_fingerprint` accessors to prevent conflating them. A transport ACK
alone therefore cannot complete authoritative world initialization.

No live discovery response advertises the diagnostic listener. It still needs
validated world configuration, authoritative initialization and ongoing world
updates before a Neighborhood entry retry can demonstrate gameplay.


## Native relay endpoint and first live transport probe, October 27

Native relay SendToList passes its address qword to 1D6BF10 -> 1D8C9F0.
The send-to branch constructs an AF_INET sockaddr with `htonl(address_dword)`
and `htons(first_word)`; the relay packet builders use the second word as the
channel. Three isolated executions of that native branch matched the expected
IPv4/port bytes, with Winsock conversion/send imports modeled. This establishes
the endpoint semantics previously left unresolved.

`LocalRelayEndpoint` fixes the address to loopback and requires a real bound
port. `LocalDiscoveryProbe` encodes a single-member MATCHING diagnostic reply
with coherent machine/user count-one fields, matching relay channel, match ID,
session word and 16-byte admission credential. A socket integration test derives
its destination/credentials from the encoded response and successfully admits
to the actual bound listener. This tests local directory-to-relay consistency;
it does not initialize a world. An additional isolated run of the native
field-list decoder accepted the exact twelve-field reply and reproduced the
address, user, machine and credential values; field setters/lookup were modeled.

A private, bounded harness now serves this diagnostic reply only while the real
listener is alive. Its default remains a negative search response after expiry;
the normal repository HTTP server still advertises no playable Neighborhood.
Fresh fourteen-file backup 20261027-131931 was verified before activating the
harness. The game logged into the local backend automatically. Screen control
failed twice with `foreground window did not report a process id`; controller
input was requested for one existing-career entry attempt. The first native search reached HTTP, but no admission datagram arrived and
the world reached error state 11. A longer read-only state/result observer is
active for the requested follow-up. No gameplay success is claimed.
