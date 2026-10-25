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
