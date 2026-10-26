# Attribute upgrade pricing investigation

Observed: the attribute screen displays Calculating upgrade cost. Please try
again in a few moments. The session remained connected. No successful purchase
or debit was observed. A separate native price service was absent from our catalog.

Read-only code inspection in owned build 5023733 found:
- CareerUpgrades_Attributes_GetPricesFromServer near 4D7D90.
- OnlineVirtualCurrency_GetPrices dispatch at 13303C0, service ID 5978B00C.
- Shared service lookup/dispatch through 13340C0.
- Price callback 1330510 distinguishes SUCCESS, partial success and failures.
- Per-item response keys are generated from ITEM_%d, FINAL_PRICE_%d, PRICE_%d
  and other currency variants. It reads an item ID and qword prices, with missing
  price values defaulting to -1. The complete attribute-specific quote and
  purchase validation remain unimplemented.

--upgrade-price-probe requires --vc-probe and its private reward ledger/profile
storage. It adds only a loopback negative pricing route. Requests are bounded to
64 KiB; health retains field IDs, types and count only. Values, raw bodies,
headers and query strings are discarded. Malformed forms are reported parsed=false.
The binary response deliberately fails with 0BADC0DE: no fabricated quote,
purchase success, VC debit, balance update or attribute mutation occurs here.
An error is expected in the live test; the point is to verify transport/schema.

Initially the user selected preservation of normal VC prices. On October 26
the user explicitly changed this to **100 VC per attribute point**. This is a
custom server policy, not a recovered original price schedule. A zero quote
must not be used merely to clear the UI error. Future purchase support must validate caps, quote identity,
sufficient balance, deduplication and durable attribute application before success.

Fresh closed-game backup verified 16 files / 6198486677 bytes before this test.
All 94 tests pass, including negative price transport, catalog ID, size limits,
shape reporting and unchanged ledger balance. Live price request still pending.


## Attribute-specific service correction

The first live attempt reached balance/profile services but no generic price
request. Tracing the attribute job's virtual dispatch confirmed a different path:
4D7D80 -> interface at 36774A0 / dispatch 10C4390 -> request Execute 627FF0 ->
4E6E40. At 4E6E5F it looks up service 6DCBB27D, not generic shop service 5978B00C.
The initial probe targeted the wrong pricing service for this screen.

The opt-in price catalog now advertises both service IDs. Its session-update
response refreshes that catalog, while all normal renewals remain minimal.
A live renewal was accepted with zero session error; the corrected attribute
request is pending re-entry to the attribute screen. No price/purchase success.

Attribute completion callback 57E060 reads an attribute/level price table. Field
68B693B2 maps to NAME and 6DBE0EA3 to LEVEL; additional qword arrays include
3526DBFB, 50496459, 3D9CE069 and E9FCBD20. Bounds include TO_LEVEL <= 75, and
current-level matching is checked. These are table/schema leads, not normal
price values recovered from the retired backend. Raw code stays ignored.

18 affected transport/renewal tests passed after the correction, including the
new service in login and explicit probe catalog refresh. No normal-pricing
purchase implementation has been enabled.

## Fresh restart observation, October 24

After a normal game exit, a focused backup verified all 13 save/settings files
(7399053 bytes). Large cache files were excluded because another full copy would
exceed available disk space; the earlier verified full backup remains retained.
Fresh login completed account, profile download/staging and balance requests.
The user opened the saved career and retried Attributes: the calculating-cost
message persisted, with zero price-probe requests and native pricing state 0 at
RVA 48E0AD0. This is a sampled state, not a function-execution trace.

Read-only tracing found reset/initialization routine 4D7FE0, called from the
attribute menu setup at 5D7FFD. It clears the state and initializes price entries
to -1, then requires a career context before choosing online pricing (4D7D80)
or a local calculation path (1130A00). The online-pricing mode sampled as 1.
The local calculation path depends on player/build data; it is not yet validated
as equivalent to normal online VC pricing. No flags, prices or attributes were
changed. Next investigation: identify where initialization returns before the
request job executes, rather than asking for repeated identical menu retries.

## Missing career registration prerequisite

Further tracing identifies the context checked by 4D7D80 more precisely:
delegate slot +180 resolves to 1122EF0, which returns the current runtime's
+118 value. This sampled as zero while online pricing mode was 1. The native
new-save callback 48C960 reads qword D5E5F21D, asserts that the server's new ID
is nonzero, and installs it at runtime +118 (48D5E6). Thus an absent server
career ID is a concrete blocking prerequisite, although menu execution timing
still needs a trace. Do not force an arbitrary ID into game memory.

New-save request dispatch 478310 looks up service EF890E83 and uses callback
48C960. An explicit `--career-create-probe` now advertises this service on login
and probe renewal. It records only bounded field IDs/types/count, rejects bodies
over 64 KiB, and always returns a negative RESULT. It allocates no career IDs,
stores no career data and never acknowledges registration. This is a transport
test, not the durable career registration implementation. Normal upgrades and
save/reload remain unverified. A fresh 13-file save/settings backup was verified
at captures/backups/20261024-224818 before switching tests.

All 96 automated tests pass, including opt-in isolation, negative registration,
no returned ID, no request values/query retention, size bounds and no stored
files created by registration requests. Live registration transport is pending.

The subsequent temporary-build test confirmed registration transport and native
display of the deliberate error. See [career-registration.md](career-registration.md)
for the 84-record shape, existing-save result and remaining persistence gates.

## October 26 first native attribute request

Following successful Finisher registration and entry to the regular career hub,
the corrected attribute service was called once. Shape parsing reports 42
records, including repeated NAME and LEVEL fields and common request metadata.
No request values are retained in health output. Runtime career ID is now
present; the missing-ID prerequisite was cleared for this build. The negative
probe intentionally returns failure, and native pricing state sampled as 3.
Do not describe the transport milestone as implemented normal-price quotes.

## October 26 flat-price quote experiment

`--attribute-prices` explicitly enables the attribute-specific 6DCBB27D service
at `/research/attribute-prices`. It requires the controlled career registry and
VC transport. The generic shop price service remains a negative probe when
enabled; it is not redirected to the attribute schema.

Quotes validate bounded inline request framing, NAME/LEVEL pairing, distinct
registered attribute names, a matching operation/career ID and levels 0..75.
They echo current levels and supply 75 cumulative price entries in both native
price arrays. Adjacent differences are 100 VC. The callback's level matching,
array stride and cumulative-to-marginal conversion were inspected in the owned
client. Native acceptance is still pending. Quotes do not establish legal build
caps, spend VC, change attributes or authorize a purchase. No purchase handler
has been enabled.

All 110 automated tests pass, including quote decoding, all marginal prices,
malformed/foreign-career rejection, catalog routing and unchanged registry/VC
balance. Before the live test the game exited normally and a fresh verified
backup captured 14 save/settings files (10922404 bytes) at
`captures/backups/20261026-115305`; large caches retain their earlier baseline.

After the restart and user connection confirmation, login/profile staging
completed with zero session error. The attribute quote route returned one
successful response. Read-only client inspection shows the runtime career ID
present and native price state **2**, replacing the negative probe's state 3.
This supports native acceptance of the flat quote table. The displayed one-point
cost is awaiting user confirmation; purchases, deductions and upgrade persistence
remain unimplemented/unverified.

The user screenshot confirms the cart is now usable, but Interior Defense x25
displayed 2600 VC. The first quote charged target zero as a point. Corrected
the cumulative table to start at zero, then increase by 100 per target level;
the unit check now explicitly covers 1, 25 and 74 points. The expected x25 cost
is 2500 VC. Native display confirmation of this correction is pending. The
screenshot shows balance zero and pending cart changes, not a purchase.

The corrected server served a fresh quote after menu re-entry. The user
confirmed that all tested one-point selections now display **100 VC**. Displayed
pricing is verified for this Finisher career; arbitrary builds and full-range
cart totals still need coverage. Checkout and persistence are separate work.

Read-only checkout tracing found `ATTRIBUTEUPGRADES_MENU::HandlePrimary` at
519B80 calls 132C0B0 and reads cart status through 132BFF0. The cart routine
calculates its total, compares against the local displayed balance and selects
status 4 for insufficient funds versus 2 for sufficient funds. A separate
`OnlineStoreCart_ApplyPurchasedAttributeData` path has references near 132BC71.
These are tracing leads, not implemented purchase/commit semantics. With the
observed balance zero, checkout is expected to encounter insufficient funds;
no earned VC or test funds were fabricated and no purchase was requested.

## Checkout transport, October 26

After the explicitly requested 100000 VC operator grant (see career-rewards.md),
the user screenshot shows that balance in-game and a 34-point cart at 3400 VC,
but PURCHASE FAILED. No native purchase HTTP route was advertised at that time.
Read-only tracing of 129FFD0 selects service **853DA8F7** for the observed
currency mode 1. Request construction is 1332040; another cart mode selects
DCB93DA1 instead. Only the observed mode is added to the new opt-in catalog.

`--attribute-purchase-probe` requires attribute prices and advertises 853DA8F7
at `/research/attribute-purchase-probe`. It records bounded field IDs/types/count
only, discards values, and deliberately returns failure 0BADC0DE. It never
credits/debits VC, mutates attributes or acknowledges a purchase. Tests verify
catalog routing, shape-only retention, malformed input handling and unchanged
balance/registry. Native transport capture is pending. This is a diagnostic
step toward purchase implementation, not checkout support.

The previous failed cart remained animated and the process reported responding,
but Escape and clicking its visible Back control did not leave the menu. No
purchase-probe request had reached the server. Closed the game normally with
Alt+F4, verified a fresh 14-file save/settings backup (10922413 bytes) at
`captures/backups/20261026-121859`, and made integrity-checked SQLite backups of
the VC ledger and career registry under its `server-state` directory. The
stored test balance remained 100000. A fresh game process returned to the main
menu and completed login/profile staging with the diagnostic service included.
Native checkout capture and Back behavior after a proper negative HTTP response
are pending; the previous menu problem is not yet fixed by a proven code change.

## Native checkout captured

After the fresh test, three checkout requests reached 853DA8F7 and received the
deliberate negative response. The latest shape contains 22 records, including
three each of ITEM_CRC (FD76CFBD), ITEM_TYPE (C1ED2239) and CLOUD_SAVE_ID
(D5E5F21D), twelve indexed qword fields, and singleton 94C3C196. Only shape
metadata is saved in attribute-purchase-request-shape.json. The ledger still
contains exactly 100000 VC; there were no profile-upload commits in this test.

Native request construction and CRC32 field-name matching identify the indexed
qwords as ITEM0/1/2_FROM_LEVEL, TO_LEVEL, PRICE and CLOUD_SAVE_ID. Construction
1332608 supplies those fields for attribute items. Response processing 1332AE0
reads ATTRIBUTE_NAME (2F228FB7), ATTRIBUTE_FROM_LEVEL (1D85F783) and
ATTRIBUTE_TO_LEVEL (8F3E5552). It passes attribute results to the cart completion
callback. The native apply path checks server/client from-level agreement and
nondecreasing to-level before 117CDF0 applies a level and 11371B0 is called.
Exact persistence effects, build-cap validation and retry behavior still need
verification. These findings do not authorize returning SUCCESS without an
atomic durable debit/attribute transaction. No more identical negative purchase
attempts are needed. The user subsequently confirmed B/Back works after the
latest diagnostic response. This verifies recoverable failure for this tested
HTTP response; it does not prove the earlier missing-service failure is fixed
in every path. Checkout success and saved upgrade application remain pending.
