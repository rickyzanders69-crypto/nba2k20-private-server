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
