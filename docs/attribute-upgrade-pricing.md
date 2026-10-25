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

The user selected preservation of normal VC prices. Do not substitute a custom
or free price schedule. A zero quote must not be used merely to
clear the UI error. Future purchase support must validate caps, quote identity,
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
