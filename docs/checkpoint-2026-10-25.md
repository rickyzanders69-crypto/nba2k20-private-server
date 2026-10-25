# Break checkpoint — October 25, 2026

Work paused at the user's request. No background testing should continue during
the break. The last test listener has stopped; its log confirms URL and cache
pointers restored with readback verification. The game is not forcibly closed.

## Latest agreed requirements

- Every MyPLAYER build/position/body type should work. No archetype whitelist.
- Builder -> skip intro/cutscenes/games/draft -> select rookie NBA team -> career.
- Add an optional Max MyPLAYER step after creation: attributes at the build's
  legal maximum, full badge potential and progression caps, no VC/grinding
  requirement, and durable save/reload. This is requested, not implemented.
- Preserve normal prices for regular attribute upgrades. The max-player option
  is a separate flow, not an undocumented change of all prices to zero.
- Keep the requested 100000 local VC reward per completed NBA game. Ledger
  policy/tests exist; native game completion/payout is not connected.
- Remove padlock-shaped build graphics entirely, with no replacement. Preserve
  Takeover selection, abilities, stats and other proper icons. Earlier shield
  suggestions were superseded by the user's explicit "just remove the padlock."
  This cosmetic change is requested, not implemented.
- Keep templates editable/reusable without silently changing existing careers.
  Fixing Edit Build permission is distinct from removing a graphic.

## Confirmed and corrected findings

The supposed padlock is the Lockdown Defender Takeover badge. Read-only native
tracing proved that builder image selection reads GetTakeoverArchetype and its
asset table. Slasher template type 1 maps to the slashing badge; Finisher type 5
maps to Lockdown Defender. Earlier explanations that called the picture a
registration lock were wrong. See [reusable-builds.md](reusable-builds.md).

The selected Finisher row allows Test Build but greys out Edit Build. The exact
edit permission rule remains unverified. The Finisher career is not visible in
the supplied career list; do not claim a complete registered/playable save.

Local login, profile storage/staging, name checks, native intro skipping and team
selection have been demonstrated in earlier experiments. Existing Slasher career
reopened without a visible error. This does not verify full gameplay/progression.

## Registration implementation and limits

The temporary Finisher build reached native service EF890E83 with 84 records.
The negative probe's 0BADC0DE appeared in-game, establishing round-trip transport.
Controlled durable registration then saved one build and returned an ID. A
follow-up with that ID was initially rejected; the latest implementation reuses
the registration only if operation, ID and build match. Unknown/foreign IDs fail.

Other corrected assumptions: native identifier slots can contain nonzero unused
words (now normalized); new saves can use reserved ID 1 as well as 0. Existing
finalized IDs are accepted only as verified retries of the same local operation.

The database stores registration/build data, not career progress. This remains
an operator-issued single-operation local test, not automatic multiuser/save
identity or import. No hardcoded Finisher/Slasher handling exists. Fifteen latest
affected tests passed, including 45 synthetic build variants and assigned-ID
retries; those variants are not proof every legal native build has been tested.
Last full-suite run passed 102 tests before the later targeted additions.

## Resume priorities

1. Inspect normal career registration/finalization and missing Finisher save;
   validate assigned-ID retry in-game without creating a different build under
   the existing operation. Preserve the private registry; do not reset IDs.
2. Identify the actual Edit Build permission. Menu code leads and ignored logs
   are recorded in reusable-builds research; no flag has been changed.
3. Implement cosmetic suppression of the padlock badge in a reversible project
   client modification, without changing Takeover or patching original assets.
4. Verify career save/reload, then attribute quote/purchase persistence at normal
   prices, then the separate Max MyPLAYER option and completed-game rewards.

All claims need native verification. The pricing route still deliberately
refuses success; do not invent normal prices to bypass the calculating-cost UI.

## Recovery and privacy

Latest closed-game save/settings backup: captures/backups/20261024-232731,
13 files, 7401621 bytes, verified. Earlier full backups with the large cache files
remain retained; low disk space prevented further redundant full copies.
Raw build/profile data, SQLite registries, memory/code captures, local paths with
account IDs and runtime hooks stay ignored. No original game asset/executable
was patched by this work.

Latest private live harness was career-registration-retry-test-20261024.local.py;
its run ended and restored pointers. Never reuse a PID/base without checking the
current process and executable build. Resume only when the user returns.
