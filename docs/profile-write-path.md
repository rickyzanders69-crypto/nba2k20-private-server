# Profile download destination and commit path â€” October 23, 2026

Status: guarded native tests now include both invalid synthetic bytes and the
private backed-up profile candidate. After correcting missing download-length
metadata, native decoding succeeded with the staging guard active. No normal
profile staging/application was enabled. See the latest test below.

## Data flow

| Stage | Evidence | Destination |
| --- | --- | --- |
| Allocate callback/userdata | 25A950, allocation 461D8 at 25AA17 | Separate callback object; userdata at object+8 |
| Configure download | 25AA96 -> backend slot 78 -> 256CF0 | Fifth argument is callback+8; stored at job+1C0 |
| Register unpack target | 256E46, 256E81..256EC0 | That temporary userdata, not primary userdata |
| Native unpack | 256FB0 -> F28260 | Temporary userdata through registered bundle manager |
| Completion generation guard | 25A790, comparison 25A7A3 | Rejects stale callback generations before staging |
| Copy to global staging | 25A813..25A93D | Allocates 461C8 bytes; copies via 2513C0 into pointer 2E09838 |
| Apply to primary | Blocking sync at 25B55E..25B568 (also 25B203..25B20D) | Calls AC7950(primary userdata, staged userdata) |

AC7950 copies part of the data and, conditionally, calls 2513C0 while preserving
several primary-side fields. It therefore must not be treated as an isolated
read-only parse. Primary getter ACA6C0 returns the inline application userdata
at 4B79990 when the primary user is present. The later persistence path remains
incompletely traced; an accepted profile can affect ordinary game saves.

## Filesystem audit

A bounded provider-path check in the running game found DEBUG rooted under the
project and PLS rooted outside it after the previous probe restored its pointer.
DataStore conversion code references DEBUG:/saves/, but that does not prove all
save routes use DEBUG. Earlier provider routing does not cover existing open
handles, the primary in-memory profile, or all platform persistence operations.
There is no confirmed full project-only write isolation for normal profile use.

## Temporary callback cancellation test

The ignored staging-guard harness reused the invalid download framing probe.
Before sending any body, it traversed the backend job list (global 43E0AE8,
sentinel +200, next +70, bound 64). It required exactly one job with vtable
20B7968, callback vtable 20B8790, job+1C0 equal to callback+8, and callback+461D0
equal to current global generation at 2E097A8.

It changed only that temporary callback's generation to a mismatching value,
verified it, and verified the global generation remained unchanged. No instruction
bytes or primary/staged userdata were modified by the guard. This deliberately
cancels completion rather than claiming full sync. The callback token belongs to
a transient game-owned object and is not restored to reactivate a completed job.

Live test: automatic login, account, enumeration and download POSTs occurred;
STAGING_GUARD verified the cancellation before invalid bytes were sent. Final
account state was 2; security-session error 0; pending request absent; URL/PLS
pointer restoration verified. Subsequent read-only inspection found no staged
userdata and the frontend still held its prior SUCCESS/29F1736B state, unlike
the unguarded invalid test's 8AF724B8/BE291E3C completion. This demonstrates the
cancellation branch for this invalid test. It does not prove valid-profile
parsing, nor absence of unrelated startup/autosave file writes.

## Next test boundary

A real-candidate test must keep this stale-generation guard active through the
entire response and verify no global staging/application. It should observe the
native unpack result separately: cancellation intentionally prevents the normal
frontend result from reporting it. Only a temporary-object decode test is within
this protection boundary. Normal sync/application still requires separate save
isolation and fresh backups before it is enabled.

## Polling observer validation

A second guarded invalid-payload run added a bounded, metadata-only poll of the
live download job (+14 and +38), checking its vtable before and after each read.
The poll observed +38 transition from zero to SUCCESS before object release,
but did not capture the native unbundle failure previously established for this
same invalid payload. These sampled values therefore cannot establish native
parse success. Do not use a zero or SUCCESS job sample to authorize serving or
applying a real candidate.

The cancellation guard verified before response transmission. Login, account,
enumeration and invalid download completed; account state was 2, security error
zero, and URL/PLS pointer restoration verified. No real profile was sent. Next
observation needs an exact execution boundary (for example a hardware debugger
breakpoint after F28260 returns at 2570DC), validated against invalid data first.
No such breakpoint has yet been installed or validated.

## Exact native return observation (cleanup failed)

A hardware execution breakpoint at 2570DC captured EAX=0 immediately after
F28260 returned for the guarded 29-byte invalid payload. This directly confirms
native unpack rejection, unlike the earlier polling samples. No real candidate
was sent and no instruction bytes were patched.

The debugger cleanup then failed with GetThreadContext error 31 while traversing
its thread records, and NBA2K20 exited. Successful register restoration/detachment
was not established. The observer was revised to remove exit-thread records,
exclude terminated threads, and attempt detach even when restoration raises.
Those cleanup changes have syntax validation only and still require a new live
negative test. Do not run a real-candidate test until clean detach is demonstrated.
The process exit releases its temporary routing pointers; this run does not
establish absence of ordinary startup writes to files.

## Cleanup validation passed

The repeat guarded invalid-payload run captured EAX=0 at 2570DC, restored the
saved hardware debug registers with readback verification, and successfully
called DebugActiveProcessStop. The game remained running and Responding=True.
The observer now requests thread query access (0x5A total rights) to check exit
status, removes exit-thread records, and verifies restored debug registers.
This addresses the prior cleanup error; it does not validate real profile data.

The harness completed with account state 2, security error zero, and URL/PLS
pointer restoration verified. A separate read-only audit found no staged userdata.
DEBUG remained rooted under the project; PLS was outside after restoration,
consistent with the documented partial routing boundary. No real candidate was
served. The next distinct step is guarded native decoding of the private candidate;
normal profile application/persistence remains outside this test boundary.


## Guarded backed-up candidate test — rejected at preflight

The private 101920-byte candidate was revalidated offline (one online section
01B49992, primary/auxiliary checksum checks passed). Enumeration advertised that
length and synthetic content ID 1. The download served the established 35-byte
gzip RESULT metadata prefix followed by the candidate, total Content-Length
101955. The stale-generation guard was verified before sending the response,
including a second check after debugger setup; existing staged data was refused.

Two native observations returned EAX=0 at 2570DC. The second additionally read
only the four-byte preflight output at caller RSP+6D0: detail 4. F28260 stores
F3DF60's result there and returns false without calling F28300 when nonzero.
Thus this candidate fails before payload decoding. This does not establish that
the preserved local profile is corrupt or that its payload schema is incompatible.

Code 4 is shared by multiple F3DF60 checks: input alignment, declared table size,
and exhausting descriptor searches (including required section lookup). It is
not a unique diagnosis. Checksums passing in the offline partial inspector do
not cover the complete native preflight contract. Next investigate the exact
failing branch and the bundle manager's required registrations; do not change
payload bytes or enable normal sync based solely on code 4.

Both runs detached successfully with debug-register restoration verified; game
remained responsive. URL and PLS routing restoration verified. Subsequent
read-only audits found no staged userdata. No normal profile application was
enabled. This still does not certify every ordinary startup filesystem write.
Candidate bytes, private harnesses and raw local logs remain ignored by Git.


## Exact failing preflight check — zero length argument

Guarded execution-breakpoint observations at F3E07E confirmed 8-byte input
alignment and the BNH signature. The follow-up captured R8=0 and RDX still equal
to the input pointer. The header declares 99480 table bytes. In F3DF60, the
F3DFE6 comparison/F3DFE9 branch rejects declared table bytes greater than R8,
leading to code 4 before registration iteration and checksum/payload decoding.
The decoder is therefore being given a zero length for this response. HTTP
Content-Length was 101955 and enumeration advertised candidate length 101920;
those wire sizes alone do not establish the length used by the native caller.

The register snapshot also contained R15=1 and an unrelated RBX value. Those
registers have not yet been initialized by F3DFEF..F3E020 on this early branch;
they must NOT be interpreted as an actual registration iteration or descriptor
position. The independently read bundle manager has one registration, section
01B49992. No missing section conclusion follows from this run.

Next trace the argument from job+1E0 through 256FB0/F28260 and the enumeration
metadata-to-job construction path. Determine whether length is lost or the
metadata mapping is wrong before changing the profile candidate. Native input
contents beyond the bounded header were not exposed by this observer.

The debugger detached with saved registers restored/read back, game remained
responsive, routing pointers restored, and the subsequent audit found no staged
userdata. Guard remained active; normal profile application was not enabled.


## Missing download length corrected — guarded native decode passed

Static trace found the download completion callback at 257D00. It reads qword
field 53D25BE9 using 1CED400 and writes that value to job+1E0 at 257D27,
overwriting the initial enumeration-derived size. Our earlier download metadata
contained RESULT only, so this getter returned zero. This explains the observed
zero input-length argument; it was a response metadata omission, not a proven
profile-format failure. The textual name of field 53D25BE9 remains unresolved.

The corrected private test supplied qword 53D25BE9=101920 alongside RESULT
SUCCESS. The gzip metadata prefix measured 52 bytes and the response measured
101972 bytes including the unchanged candidate. At 2570DC, the native return
was EAX=1 and the preflight detail was 0. This confirms native unpack acceptance
for this candidate in the temporary destination for this recorded build.

The stale-generation guard was verified before transmission; debugger register
restoration and detach succeeded. The game remained responsive, account state
was 2, security error zero, URL/PLS pointers restored, and a separate read-only
audit found no staged userdata. No normal application of the decoded profile
was enabled. This is not completed sync, successful saving, playable MyCAREER,
or MyPARK compatibility. The next boundary is isolated normal staging/application
and persistence with fresh backups, rather than removal of the guard in the
ordinary save environment.

The tracked synthetic invalid-download probe now includes its correct length
under the same field. It still accepts no real profile input and serves invalid
bytes. Its framing assertion was updated; all 48 unit tests passed. Candidate
bytes and the build-specific live harness remain private ignored artifacts.


## Host application test under user-authorized backups

The user explicitly chose PC tests with backups instead of VM isolation. The
clean VM installation was saved/stopped. Fresh closed-game backup verified:
15 files, 6194965940 bytes (private manifest under captures/backups).

The corrected candidate response was then served without the stale-generation
guard and without debugger attachment. The observer saw global staged userdata
transition absent -> present -> absent, consistent with staging and consumption
by the normal frontend path. This alone does not prove completed synchronization,
successful persistence, or all application-side state updates.

The game presented the optional NBA 2K NEWS consent screen. After dismissal,
the user's screenshot still showed “You must be online to enter MyCAREER.”
Read-only follow-up: account state 2, platform user state 1, library CONNECTED,
controller state 3/status 0, secondary status 2, frontend result SUCCESS/detail
29F1736B. The test listener ended after its bounded 90-second observation and
URL/PLS pointers were restored; it was not a persistent backend.

Next identify the exact MyCAREER online-gate condition and keep the local backend
available throughout the UI test. Do not infer playable MyCAREER or complete
sync from accepted download, staging consumption, or the consent screen. A
closed-game before/after save audit is still needed; original save bytes must
not be described as unchanged without it.


## Extended listener UI test — still blocked

The host test was repeated with the same corrected profile response and a
600-second listener window. Staging again transitioned absent/present/absent.
The user supplied a MyCAREER online-required screenshot during this test.
An immediate independent socket check confirmed 127.0.0.1:20218 was still
LISTENING, owned by the test process. The library remained CONNECTED, account
state 2 and platform state 1. No new local request appeared on MyCAREER selection
in the observed log. Thus the previous short listener window is not sufficient
to explain the remaining menu rejection. The precise frontend gate remains
unidentified; do not report a successful MyCAREER entry or fix by prolonging the
listener alone. The harness still has a finite cleanup window, not a permanent
backend deployment.


## Connection-helper rejection trace

A read-only/static investigation reviewed 11516A0 (state+4=3 and status+24=0),
its callers, and adjacent helper 11516C0. The latter requires DC37B0==1 plus
object at global 59E8F88 member+7C nonzero. Live metadata for 59E8F60 showed
member+4=0 and for 59E8F88 member+7C=0. Those are broader game-state checks;
they are NOT established as the MyCAREER online gate and were not modified.

A hardware execution observation watched only the rejecting branch at 11516B2.
An initial short window expired. A second 120-second window included the user's
report that MyCAREER still required online status; no rejection hit was captured.
The game remained responsive. Saved debug registers were restored/read back and
debugger detachment verified. This does not prove 11516A0 was called by the menu:
it could have succeeded or the menu could use another predicate. Do not treat
this helper as the confirmed source of the dialog. No code bytes or online-state
flags were patched. The extended listener from the earlier test had ended by
follow-up; no Connect attempt was requested for this predicate-only observation.


## Post-profile sync-return investigation

A new build-specific hardware observer watched four return-path boundaries in
25B1D0/25B400 to distinguish profile application from the enclosing sync result.
The game exited after staging was consumed; no PROFILE_SYNC_ROUTINE_RETURN event
was captured. The debugger reported register restoration and detach, but no
causal crash record was obtained. Routing restoration could not be verified
after process exit because the address space no longer existed. This run is
inconclusive and must not be labeled sync success or a backend failure.

A repeat using the same response without debugger attachment stayed responsive.
Read-only samples showed frontend state at 2E097A0 transition 0 -> 1, staged data
absent -> present -> absent, and last-result SUCCESS/detail 29F1736B. This state
transition follows the already-traced download completion; it does not by itself
establish the enclosing sync return or a satisfied MyCAREER gate. A provisional
monitor label for field 2E097C4 was incorrect: that field's meaning is unresolved.
The account-state comparison seen in 25B329 instead addresses 2E097C8. Do not
interpret the C4 sample as an account failure.

Static follow-up confirms the later 25B400 path may compare profile hashes and
start an upload, with startup failure returning 31561019. No such return was
observed in this run; do not infer that upload is the current blocker or advertise
a success-only upload handler without tracing request framing/persistence.


The no-debug test was stopped through its local stop marker; URL/PLS pointer
restoration verified. The game then exited normally. A full hash comparison of
the 15 baseline files found 12 matching, 3 changed and none missing. Changed:
Steam remotecache.vdf, local/TMP.BIN and remote/UserData. The audit covers the
sequence since the verified baseline, not attribution to an individual call.
Original baseline backups remain available; no automatic rollback was performed.
The native UserData change does not demonstrate a completed online connection
or successful MyCAREER save/reload. Private audit hashes remain ignored.


## October 24 backed-up retry and service-lookup tracing

A fresh closed-game backup verified 15 files (6194965756 bytes); all 48 unit
tests passed. The no-debug host retry accepted login, account and profile
responses. Frontend account state at the corrected 2E097C8 address was 9B68EB5D,
matching the reviewed comparison; frontend state changed 0->1 and a staged
profile appeared. The user again supplied the MyCAREER online-required screen.
No playable entry or complete sync result is established.

Static lookup tracing identified getter 1EF5550 returning the selected manager
at global 680C2A0 object+20 or +28 (selected by +68), not the wrapper itself.
The active manager's +68 slot is 1EF7EF0. It invokes 1EF7460 for service lookup;
a miss becomes 4221AF76 at 1EF7FB2. The internal missing-entry boundary is
1EF7507, where EDI still holds the requested service ID. These offsets derive
from the recorded build and do not prove any particular missing service.

A single hardware observation of that missing-entry boundary ended with the
game exiting, with no MISSING_SERVICE_LOOKUP captured. The observer reported
detach/register restoration. No cause for exit was established. This technique
is not validated for this menu-time trace and must not be repeated as if it had
identified a missing request. Avoid more menu-time debug retries until its exit
behavior is understood. No new response endpoint or forced online flag was added.
