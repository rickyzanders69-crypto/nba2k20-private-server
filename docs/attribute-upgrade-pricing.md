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

The upgrade-pricing policy is awaiting user preference. Preserve normal prices
unless a different policy is selected. A zero quote must not be used merely to
clear the UI error. Future purchase support must validate caps, quote identity,
sufficient balance, deduplication and durable attribute application before success.

Fresh closed-game backup verified 16 files / 6198486677 bytes before this test.
All 94 tests pass, including negative price transport, catalog ID, size limits,
shape reporting and unchanged ledger balance. Live price request still pending.
