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
establishes the native type and element width, but not yet the on-wire marker,
address byte order, or how a usable world host is selected. An integer field
with the same apparent eight bytes is not sufficient.

The client contains peer-connectivity components, but that does not establish
that Neighborhood can operate as a client-hosted world. Hosting role, endpoint
serialization, world initialization and subsequent handshake remain unresolved.
No successful discovery reply or world handshake has been implemented. The
negative probe remains explicit about that limitation and does not mutate VC
or attribute upgrades.
