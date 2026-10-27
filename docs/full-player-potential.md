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

