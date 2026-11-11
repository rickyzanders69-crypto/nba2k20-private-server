# Full potential at player creation

Requirement: every newly created MyPLAYER should immediately have the build's
full stat upgrade allowance and full badge upgrade-point potential available.
Keep the player's legal build-specific attribute caps, badge-category budgets,
and badge eligibility. Attribute purchases remain 100 VC per point. Unlocking
the allowance is separate from buying attributes or allocating badge points.
The padlock-shaped Lockdown Defender takeover picture must also be suppressed
without changing the selected takeover or its effects.

Status: not enabled. Successful attribute checkout does not implement this
creation-time progression policy. The existing single-career checkout adapter
must not be presented as support for every build.

Cosmetic progress: the separate runtime padlock suppression tool now hides the
Finisher's file-list picture without changing Takeover selection. Other artwork
remains visible. See cosmetic-padlock.md; this does not enable stat or badge
allowances and still needs other-surface checks and client-launcher integration.

## Read-only findings, October 26

The supported executable contains separate tuning names
`MaxAllowedUpgradesPercentage` and
`InitiallyAllowedOfMaxUpgradesPercentage`, plus badge tuning names
`MaxBadgeUpgradePoints` and `BadgeProgressRequiredForNextPoint`.
These names alone do not establish their current values or write protocol.

Native badge earned-point getter RVA 1121470 reads category-indexed words at
progression context +1241E; its second argument optionally subtracts words at
+12454. Badge maximum getter RVA 112B4E0 copies the registered 24 build fractions
and passes position, archetype and physical profile to RVA 17F1750. The badge
progress path compares these earned and maximum getters before incrementing.
This is evidence for per-build category budgets, not a universal point count.

The earlier snapshotted code at 17F1750 was protected/unavailable for reliable
static decoding. Read-only loaded-code inspection and independent emulation now calculate Finisher category budgets of 14, 1, 11 and 22 (categories 1 through 4); these still require UI comparison. No live badge values or save bytes have been changed. Next
step is read-only capture of the loaded career's resolved calculation, mapping
all badge categories and the durable update/apply callback before any grant.
Never equate an earned-point field with allocated badges without validating
its native serialization and save/reload behavior.

## Acceptance

- New builds across all positions receive their full legal upgrade allowance.
- Each badge category gets exactly its build-specific potential; players can
  allocate and reallocate eligible badges normally.
- Stat checkout still debits 100 VC per point and respects the build's caps.
- Repeated login, creation retries, and reloads neither duplicate points nor
  reset purchased attributes or allocated badges.
- Existing careers retain identity, team, schedule and progression.
- Cosmetic removal affects only the padlock graphic, including the builder,
  takeover choice, and career attribute screens; takeover effects persist.

The user reports that upgrades appeared saved after restart. The server ledger
independently retains all 14 receipts, 31,900 VC spent and matching stored
attribute levels (68,100 VC remaining). The reloaded client's complete 19-level
comparison has not yet been captured as durable evidence.


## Cross-career regression identified (2026-11-04)

The user switched from Finisher to the pre-existing Slasher and received
Calculating upgrade cost. The local registry contains only one career, and both
the quote registry and checkout adapter are scoped to the Finisher test operation.
The Slasher has not been imported with verified limits. The loaded runtime global
was not a reliable full Slasher context during the error (zero career identity and
empty enum context), so its values must not seed a grant or purchase contract.

The user reaffirmed full legal attribute allowance and badge budgets immediately
for every new build. The earlier 100 VC/point policy remains in force. This is
not implemented by the single-career adapter. NBA Store work is paused.

Added fixed-label quote-rejection diagnostics and tests for clearing stale errors
and excluding request data from diagnostic labels. All three pricing tests pass.
A bounded private quote capture is prepared to identify the Slasher request before
an import path is designed. No caps, attributes, badges, identity or save bytes
have been changed or granted.

The user returned to the main menu for the Slasher pricing capture. Fourteen
save/settings files, the VC ledger and career registry were backed up and verified
before restarting. The v63 listener restored routing normally. The v64 capture
retains at most two bounded local quote fixtures and prints only accepted/rejected
and fixed validation labels. This diagnostic does not make the Slasher purchasable.

### Slasher native pricing gate and offline save inspection

The v64 attempt produced no attribute quote request. Read-only native inspection
confirmed the pricing dispatcher exits when its career server-save getter returns
zero; the loaded Slasher returned zero. The listener was stopped after the user
returned normally to the main menu, and URL/cache restoration both verified.

Registry lookups now select the requested registered career instead of requiring
the single creation operation. A two-career regression verifies separate names
and limits; the 18 focused registration/pricing/checkout tests pass. This does
not import the Slasher or generalize the single-career checkout contract.

Both immutable MyCAREER backups decoded offline and passed bundle checksums,
with section 98BF80FC. Decoded files remain private under ignored captures.
Neither active save was edited. Slot-to-player mapping, native import semantics,
full attribute allowance and earned badge-budget persistence remain unresolved.

### Multiple verified checkout contracts

NativeAttributeCheckout now accepts one verified-limit path or a bounded list of
up to 64 paths. The command-line option can be repeated. Each career is checked
against its own registration digest, attribute set and native caps; duplicate
career entries fail. All supplied files are validated before seeding contracts.
Existing immutable ledger seeds and idempotent receipts remain unchanged.

A regression purchases different levels in two registered careers with different
caps, rejects borrowing the other career's higher cap, reopens the adapter and
retries both orders without a second debit. This is offline coverage, not a
Slasher import or a grant of progression/badge points. No live test is enabled.
The read-only import callback review confirms it installs the returned ID at
runtime +118, but the existing Slasher has not invoked that job.

### Native full-potential response mapping (November 4)

Read-only review located CollectAndApplyServerData at 10EA840. Badge collection
10EBBF0 reads category identifier 751229B2 and QWORD arrays: partial progress
35668754, total earned points A047433D, and spent points 2F57AF06. Native category
indices 1-4 map to FINISHING, SHOOTING, PLAYMAKING and DEFENSE by CRC-32.
ApplyServerData 10CA28E installs earned AND spent counters together. Sending
only earned points implicitly resets spent accounting: that must not be enabled.

badge_potential.full_budget_records now encodes full verified category budgets
while retaining caller-verified spent counters and partial progress. It emits no
individual badge-level fields. Replacement totals are idempotent; this codec is
not connected to a live grant route. Fresh state provenance, per-build budget
verification, a normal native apply trigger and save/reload validation remain
required. Two regression tests cover preserved allocation/progress, exact native
category IDs, replacement semantics and rejection of invalid accounting.

Reflection metadata identifies attribute tuning CRC 49616987 at offset 41B4
(MaxAllowedUpgradesPercentage) and 5E31DD8F at 41DC
(InitiallyAllowedOfMaxUpgradesPercentage), both ten-float arrays. Loaded defaults
are 0.70 and 0.75 respectively. Native consumers 17F3EB1/17F3EC9 multiply these
values in initial allowance calculation; 17F47DA uses the maximum percentage.
The native server tuning blob C7DBA89B is loaded by 17F5870 before applying
progression. Its serialized format and safe complete-baseline construction are
not yet implemented. No tuning memory, executable, badges or saves were patched.

The game closed during inspection. A fresh verified backup of 15 save/settings
files and both SQLite ledgers was made before reopening. The v65 listener uses
existing features only, with no full-potential grant enabled. Login/profile sync
succeeded. A Finisher badge-screen comparison has been requested to validate the
previous independent native budget calculation against the UI.

The user's live Finisher Badges screenshot confirms 0 earned in all four
categories and exact potential budgets 14 / 1 / 11 / 22. This validates the
previous independent calculation and category order for this build. It does
not validate a grant, reallocation or persistence. All 241 tests pass, including
the two new badge response-codec checks. The server remains on existing behavior.

Further caller tracing shows live progression application is used by creation,
import and progression-event callbacks. Player-card callbacks pass apply=false
and update a separate display player; they must not be used as a grant trigger.
The tuning archive loader expects its own reflected binary archive, rather than
raw memory or an arbitrary partial JSON object. A complete baseline-preserving
tuning encoder is still required; missing fields must not zero native tuning.

### Persistent full-potential server policy

server/mycareer/full_potential.py now implements the internal policy for any
verified build contract. It initializes the complete attribute purchase limits
and badge category budgets in one SQLite transaction, without XP, overall,
games-played or season gates. It uses the existing 100 VC/point purchase ledger;
no VC is minted and no attribute values are automatically purchased.

Verified badge eligibility supplies cumulative tier costs, so eligible tiers
and per-category budgets remain build-specific. Allocations can be changed
immediately with optimistic revisions; duplicate retries do not add points.
Immutable contract checks, per-account/per-career state, exact seed retries,
transaction rollback, and imported initial allocations preserve existing state.
The native badge response codec uses the stored allocation costs as spent points.

Five new tests cover immediate full budgets, full-cap attribute purchases with
normal VC, restart/retry persistence, free legal badge reallocation, stale menu
rejection, separate build/account limits, illegal tiers, overspending and import
preservation. This is an implemented internal server policy, NOT native client
integration. Automatic verified contracts for newly created builds, complete
native attribute tuning delivery, initial badge application/save and the older
Slasher import remain unfinished. Do not advertise the in-game feature as done.

### Native creation adapter — November 4

The complete reflected progression archive encoder is implemented in
`progression_tuning.py`. Independent replay through the supported native archive
reader consumed all 40,684 bytes and reproduced the full baseline exactly except
for the two ten-float attribute allowance arrays, set to 1.0. Private schema and
baseline stay outside Git.

`CreationPotential` adds the native tuning vector and four verified earned badge
budgets to a controlled creation response. Registration stores these additions
atomically with the assigned career identity; reserved-ID retries reuse them
after restart. Assigned-ID requests omit fresh badge accounting. A failed budget
verification rolls back registration. An optional activation hook seeds verified
attribute checkout before acknowledging creation, and can resume on retry.
`NativeAttributeCheckout.add_verified_career` supports these new contracts without
restarting the store or resetting purchases.

The private new-build calculator derives 24 attribute caps plus four badge
budgets from submitted immutable builder metadata in an independent emulator.
Replay matched the Finisher's registered caps and UI-confirmed 14/1/11/22 badge
budgets. It does not reuse the Finisher's identity or limits for another build.
All 249 tests pass. The v66 controlled creation test uses this resolver and the
native response adapter. Live creation/application, badge changes and reload
remain unverified. Automatic multi-build identity, older zero-ID Slasher import,
and general badge-allocation transport remain outstanding; do not advertise
server-wide no-grind as complete.

### Live v66 result and v67 correction

The user created a Sharpshooting Facilitator. Native UI shows 341 available
attribute upgrades, and its quotes reached the server successfully. Badge
potential exactly matches the independent calculation (1/30/15/6), but all earned
totals remain zero. Creation registered twice. No badge grant or persistence
success is claimed.

An additional independent native replay parses the actual badge wire records
through 1D86990 and collects them through 10EBBF0: all four category records are
present with expected earned totals and zero initial spent/progress. This rules
out the badge record codec as the immediate cause.

A likely creation lifecycle bug was corrected: assigned-ID creation-stage
requests previously omitted additions. Pending creation now reuses its immutable
grant on either reserved- or assigned-ID retries. A normal successful attribute
quote seals the creation persistently; later requests cannot reset badge
accounting. Non-grant career quotes retain their original read-only registry
behavior. The Sharpshooting Facilitator's creation was sealed after its already
observed normal quotes, without changing its saved badges. The v67 test audits
only reserved/assigned request classification and grant presence. All 249 tests
pass. Live v67 badge application and save/reload remain to be tested.

### Live v67 badge application confirmed

The new build's screenshot shows earned equals potential in all four categories:
22 finishing, 1 shooting, 1 playmaking, 11 defense, with matching upgrades
available and MAX meters. This matches the independently calculated server
budgets. Audit confirms the first registration used a reserved ID and the second
used its assigned ID; both responses included potential. This confirms the
creation-stage omission was material. Native badge allocation/confirmation and
reload persistence still need verification; no blanket all-build completion is
claimed.

### Badge allocation persistence blocker

The user allocated badges and returned/reloaded; selections did not persist.
No successful allocation-save claim is made. Native UPDATE_BADGE_LEVELS_JOB
CreateAndSendRequest uses service 83B654D4. That service was absent from routing,
so a successful creation grant did not enable confirmation transport.

A bounded decoder now supports the traced request: common career metadata plus
parallel badge-name, previous-tier and target-tier identifier arrays. The opt-in
badge-update probe routes that service, verifies the registered career, records
only shape, and returns a negative result without approving or storing badge
changes. Private v68 captures at most two bounded requests for offline validation.
All 251 tests pass. Per-build eligibility, durable native delta application and
allocation/reload verification remain outstanding. Fresh backup 071148 includes
17 verified save/settings files and both SQLite databases.

### Paused at user request

User requested stopping the current v68 badge-confirmation test for a break.
Stop marker issued. Resume from badge confirmation/persistence, not creation or
store work. Latest new build has full earned badge budgets 22/1/1/11, but selected
badge levels did not persist. The 83B654D4 negative capture route is implemented;
check the final v68 log for whether any request arrived before preparing a new
test. Do not assume a capture happened, approval succeeded, or badges saved.
Latest verified backup: captures/backups/20261104-071148 (17 files plus databases).
All 251 tests passed. No commit/push requested for this pause.

### v69 badge confirmation captured — November 5

After leaving the badge screen, the game sent its confirmation request to the
new route. The 1,136-byte private fixture parsed successfully with 22 badge
changes. The displayed 0badc0de matches the probe's deliberate negative response;
no allocation was approved or persisted by this endpoint. The earlier screenshot
only showed in-session selections, not completed server confirmation. Another
unchanged capture is unnecessary. Next: verify native badge eligibility/tier
mapping and implement durable delta application plus the native success reply,
then test the same career's allocations and reload. Do not create another build.

### Durable native badge confirmation implemented — November 5

Verified the captured build's native MaxLevelAllowed table (position/archetype
indexed), 94 badge identifiers/categories, five tier identifiers and per-badge
tier costs. All 22 captured changes satisfy its verified 73-badge eligibility
contract and spend exactly 22/1/1/11. Private values remain in captures.

FullPotential now applies native previous/target deltas atomically, checks
eligibility/category budgets, rejects stale changes, supports retry and legal
reallocation, and stores allocations/revisions without changing VC.
NativeBadgeCheckout binds reviewed contracts to registry digests/caps, returns
complete authoritative levels and earned/spent totals, including tier-zero
removals. ResearchServer supports this separately from the negative probe.

Offline replay of the captured request against a copied ledger committed all
22 changes; retries and server restart preserved them and VC stayed unchanged.
Independent native parsing/collection accepted the success reply, 73 badge level
entries and earned/spent totals 22/1/1/11. A new adapter regression covers native
reply, persistence, duplicate confirmation and rejected ineligible tier; policy
regression covers atomic rollback, stale changes and reallocation.

Fresh backup 20261105-014305 includes 17 verified files and both ledgers. v70 is
prepared for a positive confirmation using the same latest test career only.
Live confirmation and normal career save/reload remain unverified. Other build
contracts and automatic eligibility export still need integration; do not claim
all-build badge saving complete.

## Automatic badge contract resolution (2026-11-06)

NativeBadgeCheckout and ResearchServer now accept an internal resolver instead
of a per-career file list. Unknown registered careers resolve their immutable
registry build, validate digest/caps, initialize persistent policy without
resetting allocations, and process confirmation. Regression exercises two
independent career contracts and adapter restart without manual paths.
254 tests pass. The private native calculator now exports eligibility/tier
costs for the supplied build, and v72 wiring uses this resolver automatically.
No live result is claimed for v72. The fixed creation-operation flow remains a
blocker for arbitrary community registrations; authenticated player ownership,
automatic new-creation identity, existing zero-ID import, and end-to-end
all-build grant/save/reload remain unfinished. v71 stopped with both temporary
pointers verified restored before this work; no further game retry requested.

AutomaticCareerRegistration now provides a persistent owner-scoped pending
creation lifecycle, replacing the fixed operation for the local live test.
Different builds allocate independently; retries/restarts retain pending IDs;
normal use seals creation; identical subsequent creations allocate separately.
Assigned IDs resolve only within their trusted owner. Concurrent retry and
cross-owner tests pass. Owner context is server supplied; production
session authentication remains unimplemented. Native reserved-ID requests
lack a verified nonce: a delayed reserved-ID request after sealing cannot be
distinguished from a new identical creation. Do not claim exact-once semantics
across that boundary. Existing zero-ID save import is separate.
Full suite: 256 tests pass. Backup 20261106-023834 precedes local mapping of
existing careers to local-research-player. v73 uses automatic registration and
build-derived badge contracts, with no manually selected creation operation.
Live random-build grant/confirmation/reload remains to verify.

## Builder point-pool regression (2026-11-06)

Live second-build test reached Set Your Potential with all attributes capped
and 19 points remaining. MAX_PERCENT is shared with builder allocation math;
setting it to 1.0 changed construction capacity. The no-grind packet now keeps
MAX_PERCENT exactly at the reviewed baseline and changes INITIAL_PERCENT only.
This releases the native selected-build career pool without enlarging builder
capacity. Cached pending creation replies refresh only their tuning packet,
preserving their original badge grant. Independent native loader replay consumed
all 40,684 bytes, matched the desired snapshot exactly, and changed only ten
bytes. Fresh backup 20261106-025518 and both databases precede v74 restart.
Live builder completion and full career allowance still require verification.
