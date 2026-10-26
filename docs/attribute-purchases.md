# Controlled native attribute checkout

The user requested working upgrade purchases at 100 VC per point. The opt-in
`--attribute-purchase-limits PATH` adapter replaces the negative 853DA8F7 probe
with `/research/attribute-purchase` for one verified, registered new career.
It requires attribute prices, profile storage, VC transport and the existing
single-operation registry. It excludes the negative purchase probe.

## Storage and validation

`AttributePurchases` keeps current attribute levels, immutable verified limits,
purchase receipts and VC debits in the **same SQLite database** as the VC ledger.
BEGIN IMMEDIATE and synchronous FULL protect the debit/level transaction. A new
connection verifies the receipt and levels before SUCCESS is constructed.
Identical canonical transitions retry without charging twice, regardless of
item order. Old transitions cannot roll back later upgrades. Changed limits
cannot reset an initialized career.

The native adapter validates bounded inline raw/gzip framing, exact fields and
multiplicities, attribute item types, consistent career IDs, distinct attribute
names, from/to levels, and each item's exact 100-VC-per-point price. Unknown
attributes, non-upgradeable physical attributes, stale levels, build-cap
violations and insufficient balance return a recoverable negative result.
Storage failure never returns SUCCESS. Balance replies subtract committed
purchase receipts. This is a controlled loopback test, not multiuser auth or
automatic support for every existing save/build.

## Verified cap source

Creation request 47859E calls explicit-context 1129E60 to populate BDFE4551;
1129E60 computes a level cap through 17F1140. BDFE4551 is **a cap, not a current
attribute level**. Current native levels use 1129D70; new-career levels are zero.
9803AB6B stores the cap fraction scaled by one million.

A brief hardware-observer attempt exited with the game before collecting caps;
it was detached and not reused. Cause of game exit was not established.
After a verified 14-file backup at `captures/backups/20261026-123405`, the game
reopened and the existing Finisher career was loaded without a debugger.

An ignored operator helper copied read-only game/config pages into a separate
Unicorn emulator. It seeded only the **emulated** progression context from the
immutable registered build (position/archetype/physical profile and body data).
The optional Windows TLS memoization path used its null-cache fallback. No
instructions, contexts or data were changed in the running game. Bounded cap
calculations matched all 24 registered BDFE4551 caps exactly. Native attribute
kind tables identified 19 upgradeable core attributes. The private limit file
records those caps, initial zero levels and registration digest. The adapter
requires exact digest/cap matching before creating its immutable contract.

## Validation and live acceptance pending

All **119 tests pass**. They cover concurrency/restart deduplication, one debit
for multi-item carts, stale/invalid/over-cap orders, insufficient funds, database
failure rollback after receipt insertion, immutable seeds, native response
balance/from/to fields and opt-in HTTP routing. Oversized diagnostic tests now
send only the advertised length, avoiding Windows reset races from unread
oversized payloads while verifying the same early 413 rejection.

Before enabling the live adapter, a stable-read 14-file save/settings backup
(10922413 bytes) verified at `captures/backups/20261026-125159` while the game
remained open. Integrity-checked ledger/registry snapshots and the private
verified limits are in its `server-state` subdirectory. Earlier cache backups
remain retained. The test balance starts at 100000 VC.

The adapter is enabled, but **native successful purchase, correct visible
deduction, local save application and process-restart reload are still pending**.
Do not describe unit/HTTP success as completed in-game persistence.

## First live purchase success

Following the user-authorized restart, the game closed normally and a fresh
14-file backup (10922413 bytes) verified at
`captures/backups/20261026-134152`. Fresh login/profile sync succeeded with
checkout advertised. The user continued purchasing during inspection, so UI
automation was paused to avoid overlapping input.

The first server review shows seven successful native purchase responses and
seven durable receipts totaling 12400 VC, leaving 87600 from the 100000 test
grant. Receipts include three separate one-point 100 VC transitions followed
by larger orders. Each price equals the level delta times 100. Database
integrity, contiguous from/to transitions, current levels matching receipts
and levels within stored caps were verified. Twelve profile-upload responses
were observed by that point. This establishes native checkout and committed
server debit/levels for this career, not yet full game-restart persistence.

The user has been asked to pause purchases and return to the hub before the
restart/reload check. A final pre-restart snapshot must be taken after that
confirmation because further user purchases can change the balance/levels.
