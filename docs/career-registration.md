# Career registration research

## Confirmed on October 24

A fresh login and profile staging completed without session error. The user
reopened an existing MyCAREER save without a visible error, but runtime server
career ID remained zero and neither registration nor attribute pricing was sent.
This confirms reaching the saved career, not gameplay/save integrity or a
server-registered save.

With the explicit negative registration probe enabled, the user created a
separate temporary Finisher build and selected Start MyCAREER. The game called
service EF890E83 once. The request parsed as 84 records. The deliberate negative
RESULT 0BADC0DE appeared in the native error dialog, confirming round-trip
transport. No career ID or registration success was returned.

The companion JSON records field IDs, types and counts only. There are three
24-element groups: NAME (68B693B2), BDFE4551 and 9803AB6B. The other 12 fields
occur once. Attribute name/current/max relationships are native-code leads;
the shape alone does not establish their values or semantics. No request
values, headers, query strings, session identifiers or game payload are included.

## Required before enabling registration success

The response callback reads D5E5F21D as a nonzero server save ID and installs it
in the runtime at +118. It also reads player/build fields and checks them against
the current player. Returning an arbitrary ID or a RESULT-only success is not a
registration implementation.

The adapter still needs a validated request schema, a stable local save identity
that distinguishes two identical builds, durable allocation and retry handling,
and a response that preserves the actual build. Persisting a build digest alone
is insufficient because separate players can have identical builds. Existing
unregistered saves need an explicit migration/import path; loading one did not
automatically send a create request in this test.

Native import callback 75CBD0 is a separate lead. It reads the same save-ID field
and asserts cloudSaveId > 1. Its request dispatcher 7ADA20 looks up service
22E2392F and submits the prior ID. Import has not been advertised, implemented
or observed in a live request.

Acceptance requires: retry returns the same registration for the same pending
save; two independent identical builds remain distinct; storage failure returns
failure; close/reopen preserves player/team/season; a valid ID reaches native
pricing without memory-forcing it. Normal VC prices, upgrade purchases and
100k-per-game payout remain separate unverified features.

Backups: closed-game saves/settings verified at captures/backups/20261024-225232
(13 files, 7401237 bytes). Prior full backups with large cache files are retained.
Private captures stay ignored. All 96 automated tests passed for the current
negative-probe implementation; no successful native registration is claimed.

## Controlled durable registration implementation

`server/mycareer/registration.py` adds an explicit single-operation local test
registry. Enable with `--career-registration-db PATH` and
`--career-registration-operation UNIQUE_TEST_OPERATION` alongside profile storage.
The negative creation probe must be disabled. A new operation must be issued by
the operator for every intentionally separate new test save, even for identical
builds. Never reuse this setting as a multiuser/public registration policy.

The adapter accepts only the observed 84-inline-record framing, field types and
multiplicities; requires 24 distinct attribute names and incoming save ID zero;
and rejects unknown fields, trailing payload and existing registered IDs. It
preserves the native build records, excluding three unidentified common request
fields and the prior save ID. This is structural validation and preservation of
the local client's submitted build, not authoritative build/cap validation.

A SQLite FULL-synchronous transaction stores that build under the explicit
operation and allocates an ID above the reserved 0/1 values. Retries with the same
build reuse the ID; a changed build under the same operation fails. Independent
operations distinguish identical builds. The committed record is reopened and
verified before SUCCESS plus the echoed build and allocated ID are returned.
Headers/query strings and excluded common fields are not stored. Database and
build values belong in ignored private captures, never in Git.

This stores registration/build data only. It does not upload career progress,
implement import/migration, prove native save/reload compatibility, provide
account authorization, quote attribute prices or credit rewards. Existing
unregistered saves remain unchanged. Live callback acceptance is pending a retry
from the temporary Finisher builder. Closed-game backup verified all 13
save/settings files (7401621 bytes) at captures/backups/20261024-230801.

The prior full suite passed 102 tests; seven targeted registry tests pass after
adding response-preservation, corrupt-record and duplicate-attribute coverage.
Coverage includes concurrent retries, restart, distinct identical builds,
rejected changed operation, bounded input and storage failure without success.

First live storage attempt showed native error 4A39A50F, no committed registry
rows and zero successful route responses. This does not establish callback
acceptance. Added attempt counts and allowlisted validation-failure labels to
health diagnostics: no values are retained or exposed. A diagnostic retry is
required to identify which structural assumption differs from the real client.
Nine registration/probe tests pass. Oversize HTTP coverage sends an oversized
Content-Length without a body to test early rejection without Windows TCP-reset
timing affecting the assertion.

Diagnostic retry identified `noncanonical identifier`: the real request had a
nonzero unused second dword in identifier inline slots. The initial validator
incorrectly required it to be zero. The adapter now retains the identifier's
first dword and normalizes the unused word before persistence and retry hashing.
A regression test changes all identifier-slot unused words and verifies the
same build/response/ID. Twelve registration, negative-probe and VC tests pass.
Native acceptance after this correction is still pending; no saved registration
was reported by the failed attempts.

The next retry passed identifier normalization but failed the zero-only incoming
cloud-ID restriction. The user confirmed it occurs after Skip to NBA -> Yes.
CRC32 confirms D5E5F21D is CLOUD_SAVE_ID. PrepareServerRequest 116CD60 reads it
from the active delegate, which can temporarily differ from the idle menu's
runtime. Native setup helper 73C750 has an explicit return-1 path; finalized
import asserts an ID above 1. The controlled adapter now accepts reserved new-save
states 0 or 1, still rejecting all IDs above 1. A test verifies both reserved
states reuse the same durable operation. Thirteen affected tests pass. The
actual nonzero value from the failed request was not retained, so live acceptance
of this correction remains to be established.

The placeholder correction produced one successful registration response, then
a follow-up was rejected by the blanket finalized-ID restriction. The UI showed
the temporary Finisher builder locked. This does not prove a usable career was
saved. The adapter now accepts the assigned ID on retries only if the operation,
digest and stored build all match; unknown/foreign IDs still fail. This handles
native follow-up requests without allocating a second save or importing another
career. No saved attributes, position or body-type values are hardcoded.

Fifteen affected tests pass, including restart/retry with the assigned ID,
foreign-ID rejection and 45 synthetic build variants with exact preservation of
the submitted build fields. These variants demonstrate generic data handling,
not native legality or in-game verification of every archetype. All builds are
the intended scope; the current operator-issued single-operation mode remains a
research limitation. Do not advertise public multi-build support yet.

The game exited normally and all 13 save/settings files were backed up and
verified (7401621 bytes) at captures/backups/20261024-232731 before the retry fix.
The same existing registry/operation is retained; its allocated registration is
not reset. Native builder recovery and career reload remain pending.

## October 26 native retry accepted

After the break, the fresh prelaunch backup verified 13 save/settings files
(7402437 bytes) at captures/backups/20261026-112643. All 107 tests passed.
The existing private registry and operation were preserved.

The user opened Edit Build on the existing Finisher and reached Choose Your
Takeover, retaining Lockdown Defender. After Start MyCAREER and skipping the
intro, the supplied screenshot shows the regular career hub with the next-game
matchup against Milwaukee. The selected rookie team was not independently
identified from that opponent image.

Server evidence: two successful career-register responses, two registration
attempts with no rejection, four durable profile-upload commits, a healthy
session and no staged profile remaining. Read-only inspection confirms a
nonzero runtime server career ID. One native attribute-pricing request parsed
as 42 records. Its deliberate negative response left native price state 3;
this is not working attribute pricing or purchase support.

This verifies native acceptance of registration/follow-up and reaching the hub
for this test build. It also establishes Edit Build is usable in this session;
the previous disabled action was not evidence of a Takeover padlock restriction.
The subsequent file-list screenshot identifies this new career as Finisher —
Rockets, Season 1, Game 1. The user then confirmed that selecting this saved
career loaded MyCAREER again. Read-only inspection after that report still
shows the runtime server career ID present, session error zero and no staged
profile. The server has five durable profile-upload commits. This verifies
returning to the file list and reloading this career within the same game
process; it does not yet verify a full game-process restart or gameplay progress.
Full progression, arbitrary builds, max-player flow, rewards and MyPARK remain
unverified.
