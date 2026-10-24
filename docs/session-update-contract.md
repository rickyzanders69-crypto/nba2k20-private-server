# Experimental session renewal contract

Build: PC 5023733. Offline review of previously captured readable instructions;
no new game run or debugger attachment for this checkpoint.

Request builder 1F16760 selects /login when session+1B0 is zero and /update
otherwise. For an existing key it first looks for service B5C3A734, then falls
back to the configured Session base URL plus suffix. Thus the response handler
named UpdateRequest is a completion pump shared by both request types.

In that handler, RESULT E3920695 must be SUCCESS 504521A8. The success branch at
1F1776E reads qword SESSION_KEY DA780E45; zero fails with 6513AD58 at 1F1778A.
At 1F178AE the returned key is passed to manager installer 1EF8290. At 1F178E8
it looks up nested service catalog B5017D25. A null lookup branches at 1F17902
to 1F179FD, skipping catalog decoding and manager loader 1EF6C00. This supports
a minimal renewal response retaining the same synthetic key and omitting catalog.
Other optional timing/configuration fields and later completion behavior are
not fully mapped. Omitting them is an experimental subset, not a full protocol.

The implementation is a separate --session-update opt-in requiring
--profile-bundle. Default renewal remains 501. Binary framing remains gzip
plus VCFIELDLIST_SIZE; renewal has no downloaded profile or service catalog.
Tests assert the exact minimal fields, original login catalog, default denial,
HTTP framing, private-body nonreflection and renewal counter.

Confirmed: shared completion path and the above branches in captured code.
Unconfirmed: native acceptance of this minimal renewal in a fresh live run,
its long-term timing behavior, full sync completion and MyCAREER access.
The earlier game exit followed a renewal request but has no established cause.
Do not infer that this change fixes that crash or unlocks gameplay.

Next live test should use the verified save backup, no debugger, a bounded
listener window and this explicit flag. Record renewal counts and whether the
client stays running; examine native session state before another MyCAREER retry.
No save restoration, game restart or live test was performed for this checkpoint.


## Live follow-up: October 24

A fresh 17-file verified backup preceded the no-debug host test. The tracked
profile server with explicit session_update=True served one login, one account
response, two enumeration/download cycles, and three separate renewal replies.
After renewals, bounded metadata samples retained a session key, no pending
session request and security error 0; the game remained running and responsive.
This establishes acceptance of this subset in one run, not lifetime correctness.
The user still reported the MyCAREER online-required dialog. The test was stopped,
both runtime routing pointers were restored with readback, and a normal close
request exited the game. No debugger, forced online flag or new endpoint was used.

The read-only inspector now reports session presence, key-presence boolean,
pending-request boolean and last-error code. It never emits a session key.
Native completion tail 1F182F9 stores the returned key, 1F18322 clears pending,
and 1F18330 sets SUCCESS, consistent with the observed post-renewal metadata.

Menu investigation located AngelScript bindings for MyCareerMenu_Landing_Primary
(5C23C0), overlay InputPrimary (579440) and InputOnline (579410). The overlay
functions enqueue actions via 93C8C0, which writes a per-action slot; this is not
the rejection check. These may refer to a later career landing screen. Do not
claim they are the exact main-menu rejection path without tracing their consumer.
Raw code and captures stay private. No playable MyCAREER or save round trip exists.


Post-close file audit: 12 baseline files matched; Steam cache record, TMP.BIN and
UserData changed. The two old CrashReport files disappeared from active settings
but remain in the verified pre-test backup. No original save rollback was done.
The preserved old dump predates this live run; exception 80000003 at 1DB2B3F,
with companion report RBX=887A0005. Microsoft labels that register value
[DXGI_ERROR_DEVICE_REMOVED](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/dxgi-error).
The register alone does not establish crash causation. Do not blame the old
renewal response based solely on timing. This run ended via a normal close.
