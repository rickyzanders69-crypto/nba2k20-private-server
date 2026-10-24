# Connection predicate follow-up - October 24, 2026

Status: static evidence from a private loaded-code snapshot. This is a narrower
lead, not identification of the exact MyCAREER dialog callsite or a working fix.
All RVAs are specific to the executable hash recorded in static-analysis.md.

## Composite predicate

Function 1317F80 returns true only after these checks:

| Order | Check | Evidence from prior live tests |
| --- | --- | --- |
| 1 | ACA6C0 returns primary userdata | Not newly sampled in this pass |
| 2 | DD3520 returns account state 2 | Observed in accepted account tests |
| 3 | 1EF1EB0 member+80 exists, pointed object+8 equals 1 | Observed in accepted account tests |
| 4 | 163D840 checks library-connected, platform and account state | Decoded and metadata conditions passed in current run |
| 5 | 25B760 returns nonzero frontend sync state | Observed state transition 0 to 1 |

1317F20 uses the same sequence with inverted final result. The reviewed
1317FE0 sequence ends by clearing EAX; do not infer a useful extra state from
its call alone. Exact conditions and callers were instruction-decoded from the
snapshot, rather than asserted from raw E8 byte matches.

Callers 1317410 and 1317D70 combine this predicate with 1003EF0 into a small
connection-state decision. A property dispatcher at B1E3EC/B1E40C exposes the
inverted predicate as booleans. These references make this a stronger shared
frontend lead than the earlier unrelated helper, but none alone proves the
specific MyCAREER error path.

## Startup synchronization consumer

137ABF0 calls 25B1D0 and contains the diagnostic Startup_ObtainOnlineUserData.
At 137AC8D it maps result 52ACF7B8 to displayed error D297E994 when no prior
startup error exists. This provides a code-derived explanation for one earlier
screenshot's error mapping, without proving why that earlier result occurred.
Its later branches inspect sync result/output before choosing another startup
error. This should be distinguished from accepted native bundle decoding.

## Snapshot limitations and next check

The file-backed executable bytes differ from the previously decoded loaded code.
A normal launch plus read-only process access (0x410) captured only .text, .rdata
and .pdata into ignored project storage. No debugger, memory writes, profile
memory, certificate changes or network redirection were used for this snapshot.
The game then received a normal close request. The first request during startup
did not find a closable window; a later request succeeded.

Selected functions, including 1317F80, decode coherently and match prior runtime
observations. The snapshot's 163D840 bytes do not form a coherent reviewed
implementation. Do not interpret those bytes as its behavior. The next useful
observation is the readable implementation or result of this additional
predicate during the accepted connection flow, using read-only acquisition.
Do not patch its return or add guessed services to satisfy it.

Raw code snapshots, disassembly and metadata remain ignored and must not be
published with the repository. No playable MyCAREER or complete connection is
established by this analysis.


## Additional check resolved and repository mode validated

After accepted account/profile traffic, a read-only code read of 163D840 decoded
its implementation. It requires E4C8F0 != 2081F177, platform user+8=1 and account
state=2. E4C8F0 maps library status 5E75065A to 6ECA796C and all other statuses to
2081F177. Thus the additional check repeats the known connected library/platform/
account requirements rather than establishing a newly missing service.

The tracked inspect_connection_state helper samples the exact metadata sources
without invoking native functions or writing memory. Current sample: primary
userdata present, account state 2, platform state 1, library connected, frontend
sync nonzero, no staged userdata. All source conditions for 1317F80 pass. This
is a derived expectation, not an observed function return, and does not identify
the actual MyCAREER dialog check.

The repository server's opt-in profile mode successfully handled one login,
account, enumeration and download sequence, with consumed staging. The private
live version also answered one Session/update with login-style metadata; after
that the user reported a crash. No causal fault evidence was obtained. The
tracked version now returns 501 for update rather than guessing its semantics.
No live retest of that update change has occurred. See connection-requirements.md.
