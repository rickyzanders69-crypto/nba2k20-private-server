# Neighborhood store implementation status

Scope: Swags and 2K Shoes, followed by owned inventory, equipment and durable
reload. This does not claim either store is functional yet.

## October 28 native entry test

A clean game restart completed local login/profile staging and loaded the
existing Finisher — Rockets career into Neighborhood. The user entered Swags;
the interior and store interface appeared, but the catalog read `Page 1 of 0`.
The displayed balance was 68,100 VC. The active world stream remained connected,
with movement updates accepted and no rejected messages. Store entry alone is
not evidence of catalog, checkout or inventory support.

Read-only inspection of the pinned PC build identified these request paths:

- RVA 0x496060 obtains service 0xCD58A443 and constructs a page-filtered request.
  Field 0x952EF509 is a narrow query string, 0x6149DF8B a boolean true, and
  0xD5E5F21D the current account identity. Exact response layout remains unknown.
- Its public page table includes `TKWORLD_PARK_CLOTHING_STORE` for Swags and
  `TKWORLD_FOOT_LOCKER` for the shoe store. These are native labels; do not rename
  or invent item identifiers from the visible storefront name.
- RVA 0x4787E0 obtains service 0xC39A9528 for the named online-store inventory job.
  It adds the account field and a `PAGE:` filter. Inventory page labels include
  `CLOSET_NBA_CLOTHING`, `CLOSET_PARK_CLOTHING` and `CLOSET_PROAM_CLOTHING`.
- RVA 0x4969E0 also uses 0xC39A9528 with the public query `TYPE:STORE`.

These service IDs are not present in the current local routing fixture. No live
store request body or successful store response has been captured yet. Native
request construction is code evidence, not a verified response contract.

## Completion gates

1. Route the verified catalog/inventory services to bounded local diagnostics;
   retain private fixtures without printing identities or committing captures.
2. Decode layout and item response contracts and use real compatible item IDs.
3. Render a nonempty Swags catalog and a nonempty shoe catalog independently.
4. Implement server-validated prices and atomic, retry-safe VC/ownership writes.
5. Verify owned items, equip/unequip, career context, normal exit and restart.

Do not enable checkout from a synthetic catalog or report equipped-item saving
until an actual native purchase and reload have been checked.

Opt-in catalog/inventory routing and bounded metadata-only negative HTTP handlers
are now implemented. They advertise both services on login and renewal. The
full 194-test suite passes. Native delivery of these new routes remains unverified;
checkout and ownership responses remain disabled for these diagnostics.

Live follow-up: Swags reached the opt-in catalog route once and inventory route
twice. The native interface displayed 'No items were found in the store'. Both
request bodies failed the existing response-fieldlist shape inspector. Routing
is verified; request framing and response content remain unresolved. No native
checkout occurred in this test.

## Native string-length correction

Read-only code inspection found that serializer 0x1D878B2 writes marker
0x7A4D534C with UTF-16BE bytes and a byte length including its two-byte
terminator. The existing inspector incorrectly multiplied this length by two.
Isolated execution of that serializer branch verified both public store page
queries and a synthetic non-ASCII string. String getter and length helpers were
modeled; no game method was invoked and no live payload was used. The inspector
now honors byte lengths, rejects odd/truncated lengths, and retains metadata
only. This is a confirmed parser defect, but its role in the live store-body
failures still requires another native request.

The next native attempt confirmed inventory parsing succeeds after the wide-string
fix (query wide string plus account qword). Catalog parsing still fails. Store
diagnostics now classify parser failures using fixed labels only, without exposing
exception text, request values or payload bytes. The visible 'No items' response
is still deliberate; no catalog or ownership success is implemented.

## Paused checkpoint — October 28

Paused at the user's request before the classified catalog retry. Swags opens;
inventory request parsing is verified after the byte-length correction. The
catalog request still fails parsing, and its new fixed-category diagnostic has
not received a native attempt yet. Resume by starting a fresh backed-up local
test and checking that category before changing response schemas. Do not infer
catalog success from inventory success. Store checkout, owned-item persistence,
equipment saving and 2K Shoes entry remain unverified. Latest full suite: 195
tests pass. Private captures and backups remain local and excluded from Git.

## Catalog response investigation

The classified native attempt fails specifically at wide-string termination.
A second isolated serializer check prefilled its destination with 0xA5 and
verified that the native wide-string branch reserves two ending bytes but does
not write them (three synthetic cases, getter/length helpers modeled). Store
request metadata inspection now explicitly permits that bounded reserved ending;
other diagnostics retain strict terminator checks. Odd lengths, out-of-range
references and unterminated narrow strings remain rejected.

The CD58A443 completion callback resolves to 0x49C620 through its vtable +0x70.
It calls SetStoreItemsCache (0x4A2650). The cache consumer checks result E3920695
and accepts compressed structured-text sections via helper 0x497390, which
reads the compressed byte field, obtains its declared expanded length, inflates
through 0x1D4E310 and parses through 0x1CF5840. Token handling at 0x1CF5070
identifies JSON containers. These observed field pairs need full validation:

| Compressed data field | Expanded length field | Consumer |
| --- | --- | --- |
| A6B5B9F8 | BF8684DD | 0x4A1400 |
| 603BD442 | 5AB6FDF4 | 0x4A11F0 |
| FCF1A9F7 | 5A08D451 | 0x4A294D and following |
| 732661A7 | E53F7A42 | 0x4A2B15 and following |

Public static-name CRC matches include item_id, instance_id, attribute, title,
description, thumbnail, name, guid, vendor, cell_type, cell_size, flag, children
and version. A name match does not prove an entire item schema.

The installed manifest provides real store thumbnail paths and
store/store_build_metadata.iff. Extracting that 207-byte asset by its manifest
offset produces packed/encoded data, not a usable JSON catalog. The observed
public runtime item registry has zero buckets, so it cannot supply item
definitions yet. No fabricated item IDs or success response have been enabled.
Next work is to recover the layout/item JSON contracts and valid equipment
bindings, then implement and validate a nonempty catalog response.

## Read-only native fallback catalog response

Read-only inspection recovered an embedded 51-record fallback item JSON array.
Twenty-eight records carry explicit clothing cnames; the initial private catalog
uses only those entries, with their original native IDs, tag CRCs and prices.
The payload itself stays in ignored captures and is not distributed in Git.
The native fallback Swags directory JSON is also preserved privately. It covers
formal tops, bottoms and shoes; this is not the complete online store inventory.

server/stores/catalog.py implements an opt-in compressed A6B5B9F8 price-section
response with declared expanded byte length BF8684DD and version 80592DD9.
Requests are bounded, typed and restricted to the native Swags page. Unsupported
pages retain the negative diagnostic. Inventory writes, equipment grants and
store checkout remain disabled. No shoe-store restoration claim follows.

The generated 28-entry response was inflated successfully with isolated native
helper 0x1D4E310; stack/memory helper imports were modeled. The declared length,
JSON entry count and ending NUL matched. This verifies compression compatibility,
not layout/equipment bindings or native item rendering. HTTP tests check repeat
responses without profile or VC mutation; the full 200-test suite passes. A fresh
backed-up native browse test is required before claiming the catalog displays.

Live catalog follow-up: one nonnegative catalog response was delivered, both
request shapes parsed, and the native cache contains all 28 price records.
The user saw no error but Page 1 of 0. Read-only native state confirmed nine
layout stores with zero pages. This is catalog-section acceptance, not browsing.

A separate layout service 8F8F3E0C is requested at 0x1311D7F and completed at
0x1311AA0. The response supplies zlib-compressed JSON in E1E79306 and its
expanded length in 6CB1BD26. The callback parses it and invokes SetStoreLayoutCache
(0x4A2C10). Requests include account D5E5F21D and context F821A709 qwords.
A positive root version is necessary: 0x4A0810 skips a version equal to the
cache's initial zero. The opt-in layout response now uses the native built-in
Swags directory, privately extracted and assigned version 1. It defines one
page with Top, Bottom and Shoes cells. Bounds and read-only HTTP tests pass.
Native page rendering, selecting a category, equipment definitions and store
purchases still require separate verification.

## Swags browsing verified and checkout storage preparation

The native directory displayed Top/Bottom/Shoes, Page 1 of 1. Selecting Top
showed suit jackets with names, color descriptions, thumbnails and 0-VC prices.
Directory tile artwork still shows missing-image placeholders. This verifies
limited native clothing browsing, not a complete Swags or 2K Shoes inventory.

StoreInventory now supplies transaction-safe internal ownership and per-career
equipment storage on the same SQLite database as the VC ledger. Store debits
participate in the common balance calculation. Catalog prices are authoritative;
permanent clothing ownership prevents repeat charging. Receipt insertion, debit
and ownership grant are one transaction. Equipment requires ownership and a
reviewed item/slot binding; unmapped items cannot be equipped. Tests cover database
reopen, free items, partial carts with owned items, concurrent duplicates, invalid
items, incorrect slots, unequip and insufficient-funds rollback.

This storage is not yet connected to native clothing checkout/inventory/equip
messages. Those native contracts need separate verification. The checkout handler
now records only field IDs/types for a catalog-enabled attempt, while unsupported
clothing orders still receive a failure through the existing attribute adapter.
This diagnostic cannot authorize a clothing purchase. Both game-save backup and
SQLite VC-ledger backup are verified privately before the next native attempt.

## Separate clothing purchase service

The first jacket checkout did not reach the attribute checkout handler at all.
Read-only tracing found the permanent-item path chooses service DCB93DA1 at
0x1331CB0; the alternate 853DA8F7 path is for the previously observed checkout
kind. The normal builder 0x1331D50 adds account D5E5F21D and a compressed JSON
cart in byte field 3D366503. Builder 0x132D5A0 writes item_crc, item_type,
savebound, count and expected_price. Permanent ITEM type is 298EC8AA. Custom
items additionally use attribute data and are excluded from this adapter.

NativeClothingCheckout now validates that narrow permanent-item contract against
the immutable browsing catalog and an operator-verified local identity. Unknown
items, changed prices, other types, quantities other than one, coupons and
save-bound items are rejected. The atomic inventory transaction provides the
receipt balance and durable ownership; the native reply pairs FD76CFBD item IDs
with 8F1FA615 instance IDs, consumed at 0x4A2CC0 by the native completion path.
One permanent copy per account uses a stable server-assigned instance ID equal
to the reviewed item ID. The inventory reply returns owned item_id/instance_id
JSON records through compressed section 603BD442 and expanded length 5AB6FDF4.
The native owned-record parser allows an absent attribute object (0x49FD5D).

These adapters remain opt-in, single-local-account compatibility tests. Clothing
purchases are not routed through or substituted for attribute checkout. Offline
tests verify receipt fields, account binding, retries, database reopen, malformed
carts, wrong prices, insufficient funds and HTTP inventory retrieval. Native
purchase success, wardrobe/equip behavior and restart still need live validation.

### Checkout career binding correction (2026-10-29)

The native D5E5F21D field identifies the career save, not the Steam account. The first live checkout was safely rejected because the test configured a Steam ID. Read-only comparison matched the field to the existing verified attribute-limits career ID. Checkout and inventory now require that verified career ID through store_career_id / --store-career-id; mismatches remain rejected. No purchase receipt or ownership was created by the failed attempt. All 212 tests pass. Native purchase, equip and reload validation remains pending.


### Live ownership and wardrobe check (2026-10-29)

The corrected career binding accepted two free jacket checkouts and persisted two ownership records with zero VC debited. The client exited the store after checkout; native receipt consumption and equipping remain unverified. Opening Clothes produced an online-inventory error. Its request adds boolean field 35E1174C, which the prior strict two-field parser rejected. The read-only inventory adapter now accepts that optional boolean (only 0/1), retains verified-career and supported-filter checks, and rejects duplicate fields. Regression coverage verifies ownership retrieval, malformed flags and wrong-career rejection without additional debit.


### Paused checkpoint (2026-10-29)

The wardrobe still failed after accepting the optional check flag; the live server recorded zero inventory success responses. Read-only native code at 0x478908 references the closet-page table at 0x220B5C0: NBA, PARK and PROAM clothing. The current unvalidated follow-up adds the NBA/PROAM filters and a static inventory rejection label in health, without logging request values. These follow-up changes are not yet tested or enabled live. The user requested a break; v36 has ended; its log reports the game had exited, so cleanup correctly skipped process-memory restoration. Resume by testing these changes offline, backing up normally from the main menu, then starting a fresh live session. Two free jacket ownership records already persist; do not repurchase them for the wardrobe test.


Resumed: all 214 tests pass with coverage for the native NBA/PARK/PROAM closet filters, owned-only replies and unsupported-page rejection. Fresh saves and SQLite backup verified before v37. Live wardrobe retrieval/equipping remains pending; the two existing jacket records are preserved.


The next live result rejected an unsupported inventory filter even with the three known closet pages. v38 adds only privacy-safe filter structure: length, fixed vocabulary matches, NUL-boundary flags, ASCII status and checksum. It does not expose the request string or career identity and does not broaden grants. All 214 tests pass; the next wardrobe request is needed to identify this remaining format difference.


### Exact wardrobe bootstrap filter identified (2026-10-29)

v38 reports 22 ASCII characters, only LOOK_CATEGORY:/CUTSCENE vocabulary, CRC32 6c19864b. This exactly matches LOOK_CATEGORY:CUTSCENE, the native literal at RVA 0x220B770 selected by 0x478958. The adapter now accepts this exact filter alongside the three closet pages. It only retrieves existing ownership, retaining the verified save and optional boolean checks. Focused native clothing tests pass; live wardrobe response acceptance and equipping remain pending.


### Native wardrobe opens (2026-10-30)

v39 returned one successful inventory response for the verified LOOK_CATEGORY:CUTSCENE filter with no rejection. The user screenshot shows the Top/Bottom/Shoe wardrobe and a clothed player. This verifies native acceptance of the inventory response and removes the initial inventory error. It does not yet prove the two purchased jackets are selectable, that the displayed outfit is a purchase rather than a default look, or that equipment persists after reload. Requested an explicit purchased-jacket selection and normal save/reload check; no additional purchase needed.


### Equip persistence remains unresolved (2026-10-30)

User reports the equipped jacket did not survive a normal main-menu/reload cycle. v39 health records four committed online profile uploads, three successful inventory replies, and zero new purchases. This proves profile uploads occurred but does not prove their payload contains or restores the selected outfit. Native EquipDefaultClothesForCloset at 0x1104350 references USERDATA_MYPLAYER and iterates per-closet equipment; WORLD EQUIPMENT EquipItem at 0x17D26C7 is a different path and must not be assumed to be the wardrobe save endpoint. Existing durable StoreInventory.equip is not yet connected to a verified native wardrobe operation; no fabricated binding or auto-equip is enabled. Next investigation: identify wardrobe change serialization/restore in MYPLAYER_EQUIP_DATA and compare immutable local profile revisions without exposing player contents. User asked to return to main menu before any test switch.


Session stopped normally after the user reached the main menu; URL/cache restoration verified. New 14-file save backup and SQLite integrity-checked backup: captures/backups/20261030-050009. Five recent immutable profile revisions pass bundle checksum validation and differ in compressed content; this alone does not identify outfit fields. No persistence patch applied. Both owned jacket records remain present.


Outfit investigation: the online bundle primary payload is zlib-compressed; recent decoded revisions have a stable 276378-byte extent with small differences. Raw item IDs and cname CRCs were not found in the last revisions, but the serialized schema may encode them differently, so absence does not prove the selection was omitted. No speculative outfit mutation applied. Prepared v40 with a private initial revision reference and verified save/SQLite backup for a controlled before-equip/after-equip/after-reload comparison. A new selection test must be staged before changing the outfit.


The controlled v40 selection changed the preview but not the live brown-shirt Neighborhood character. Profile uploads increased from zero to two; 65 decoded profile bytes and four local files changed. This narrows the immediate failure to applying the look, without proving persistence. Neighborhood traffic includes ignored ED71349E/USERDATA messages; native 0x1038268 handles USERDATA and 0x107A1C3 sends a 0x461C8-byte userdata block. Existing old captures inflate to exactly that extent, but are not current selection evidence. v41 retains fresh bounded private interaction captures with unique names so the prior captures cannot suppress the new before/after pair. No speculative echo or equipment mutation enabled.


### Restricted userdata loopback test (2026-10-30)

Fresh v41 USERDATA captures inflate to 287176 bytes. The selection update differs by 38 bytes from the prior update, including a localized range beginning at 0x1530B. This proves the message changes around selection, not its field meanings. Added an opt-in single-client loopback adapter: registered stream identity, zero native context, exact two fields and USERDATA subtype, bounded complete zlib stream with fixed native expanded extent, and byte-preserved payload. Only the outgoing transport sender changes to the configured server identity. No grant, profile write, broadcast to other players, or fabricated outfit is performed. Default remains disabled. Offline replay of all three fresh private captures passed; all 217 tests pass. Native application and persistence remain unverified until the backed-up live test.


### Category correction and regular Neighborhood test catalog (2026-10-30)

Screenshots confirmed the earlier jacket edits were in Suits, while Neighborhood → Look 1 → Top lists only the brown starter tee. Thus the unchanged Neighborhood character did not establish an equip/persistence failure: the earlier conclusion was premature. The userdata loopback returned three validated replies without changing the character and remains disabled; it is not a verified fix.

Read-only native equipment registry traversal (lookup helpers F69AC0/F69BE0 and F6AE70) recovered 23151 local definition names, each matching its registered name CRC. Existing casual fallback items independently establish LOOK_CATEGORY:STREET and PAGE:CLOSET_PARK_CLOTHING tag hashes. The new builder adds only selected, hash-verified TOP definitions with stable server-assigned product SKUs, zero test prices, STREET tags and a separate Neighborhood Tops directory page. Private native content remains outside Git. Three verified regular tops are added to the preserved 28-item catalog (31 items, two directory pages); Suits is labeled separately. All 219 tests pass. Native browse/purchase/equip/reload of regular clothing is pending. Fresh save/SQLite backup verified before v44.


The first regular-top live test displayed the new directory but locked it and reported no items. Server health confirms 31 catalog entries were returned; native acceptance/filtering of the three new products is not yet proven. The new top metadata used a minimal five-tag list, while installed tops have additional eligibility/slot tags. The builder now requires a verified native TOP template in the existing catalog, preserves its other tags, replaces its old store-category tag and adds STREET/PARK bindings. The custom group/title are shortened to SERVER_TOPS/NEIGHBORHOOD. Unit coverage verifies native template tags are preserved and old category membership removed. This is a pending compatibility correction, not yet a verified fix for the empty directory.


### Paused checkpoint: missing product definitions confirmed (2026-10-30)

The second regular-top test still reported no items. Read-only native inspection confirms the cache contains 31 price records, including ten tags on each new top. The parsed Neighborhood directory has the expected category CRC 74A5C973. Crucially, each new price record's product-definition pointer at +0x170 is null, while original items have non-null definitions. Native 4A1400/4A1563 reads prices/tags through 49FD90 and resolves product IDs through the separate registry at 5A8BAA0 using 12DC0F0. The cname embedded in the price JSON does not register a product definition. Therefore changing more tags is not sufficient; server-assigned SKUs require a verified native product-definition loading path before these regular tops can display. Do not claim the new catalog works or repeat unchanged item retries. Next: trace native registry population and its legitimate metadata service/resource response. The userdata apply probe remains disabled and the outfit-category correction still stands. User requested a break; v45 stopped and normal routing/cache restoration checked.


### Existing native product IDs recovered (2026-10-30)

After login, the product registry contains 31663 nodes. The product definition stores its native ID at +0x54 and cname at +0x108 (the earlier +0x58 interpretation was incorrect). Read-only export matched 5963 products to the separate verified clothing-name registry. Thus no new native product-definition injection is needed for existing products. Selected three unambiguous matching native products: a gray tee, white Staple tee and hood-up black Staple hoodie. The builder now requires an exact single product match with consistent embedded ID and name CRC, rejects missing/ambiguous/mismatched definitions, and uses that native ID instead of an invented server SKU. New private catalog remains 31 entries and two pages; metadata/layout version raised for the test. The original white/black solid tee IDs were not present as unique native product definitions and are not claimed restored. Fresh save/SQLite backup verified before v47; userdata loopback remains off. One full-suite run had an unrelated local socket-abort failure; the focused profile/catalog tests then passed, and a clean full-suite rerun follows.


Clean full-suite rerun: all 220 tests pass. Native regular-top browsing/purchasing/equipping still requires live validation.


### Regular Neighborhood clothing verified live (2026-10-30)

The v47 catalog displays all three selected native regular tops with their names and thumbnails. One free hoodie checkout succeeded; durable ownership now contains the two earlier suit jackets plus the hoodie, with zero clothing VC deducted. The user equipped the black hood-up Staple hoodie and provided a screenshot showing it on the live Neighborhood character. After the requested normal main-menu/reload check, the user supplied another Neighborhood screenshot with the same hoodie still equipped. This verifies purchase, ownership retrieval, live application and reload persistence for this tested item, with the userdata loopback disabled. It does not establish coverage of every catalog item or every clothing slot.

Checkout also exited the store to Neighborhood. That behavior remains unresolved and must be investigated separately; successful ownership and equipment do not establish that the store transition is correct. No further purchase is required to prove the current hoodie result. Offline suite remains at 220 passing tests from the unchanged implementation.

### Successful checkout explicitly leaves the shopping menu (2026-10-30)

Read-only inspection of the current native cart callback pointer resolves to RVA 0x131D260. The purchase completion path at 0x1379B20 maps result zero (success) to callback state 2. The callback checks exactly that state, sets MyPlayerStoreMenu status 3 through 0x131F9C0, and calls Process_PopTo at 0xB71970 with the enclosing menu descriptor at 0x217D710. Failure states do not take this branch. The callback contains no response field for keeping the shopping menu open. This identifies a deliberate client menu transition on successful checkout, consistent with the observed return outside Swags; it is not evidence of a failed purchase or lost ownership.

No server-response change or executable patch was made to suppress this native transition. Staying in Swags would require a separately designed client UI change; returning a failure or withholding success would misrepresent the committed transaction. The tested hoodie purchase/equip/reload remains verified. User returned to the main menu; fresh 14-file save/settings backup and SQLite integrity-checked backup were made under captures/backups/20261030-161101 before stopping v47. Native metadata and private captures remain excluded from Git.

### Expanded Swags sections prepared (2026-10-30)

The private catalog now preserves all 31 previous entries and adds 32 uniquely registered native T-shirts and 32 uniquely registered native hoodies (95 total). Separate T-SHIRTS and HOODIES pages use independent category tags; the three previously tested regular tops remain on FEATURED, with the original formal categories preserved. The reusable builder accepts validated category/title arguments, rejects duplicate directory categories and preserves native eligibility tags while removing the source group's membership from newly added items. Tests cover sequential group construction and category isolation. All 222 tests pass. The new entries use zero test prices, and existing ownership remains untouched. New-item native browse/purchase/equip validation is pending v48; the earlier hoodie result does not establish every new item works. Fresh 14-file save/settings backup and integrity-checked ledger backup: captures/backups/20261030-161941.

### Bulk cart limit correction (2026-10-30)

The user confirmed the new clothes appear, then checkout of the large cart failed. Live v48 health identifies `invalid clothing cart count`, with zero successful purchases in that session. This rejection occurs during parsing, before ownership or VC writes. Both native checkout and StoreInventory still enforced the initial 24-item research limit. Native cart storage is 0x11C60 / 0x2D8 = 100 entries; the completion result array is 100 records of stride 0x20 (count at +0xC80). Both layers now share MAX_CART_ITEMS=100. Payload expansion bounds, unique reviewed IDs, quantities, price validation, career binding and atomic purchase behavior remain enforced. Regression tests exercise a 95-item cart and receipt, retry identity, 100-item ownership after reopening, unchanged free-cart balance, and rejection of 101 items before any grant. All 223 tests pass. Live bulk purchase remains pending a backed-up server switch; the running v48 process still uses its previously imported limit.

### Expanded clothing checkout verified live (2026-10-30)

With v49 and the shared 100-item cart limit active, the user reports checkout succeeded. Health records one successful purchase and no purchase rejection. SQLite contains 40 owned clothing items total (37 more than the previous three), with zero clothing VC deducted. This verifies the formerly rejected larger-cart checkout and durable ownership write for this transaction; it does not prove all 95 catalog items were bought or that each new item equips and survives reload. Next verification is selecting one newly bought tee or hoodie in Neighborhood clothing and checking it after a normal main-menu/reload cycle. Fresh pre-test backup: captures/backups/20261030-163126. All 223 offline tests passed before the live switch.

### Store-exit connection error: expired test listener (2026-10-30)

After the successful expanded purchase, the user encountered 727e66ac outside Swags and again on career entry. v49 comms health reports expired=true with zero rejected messages; the HTTP/store server remains available and the purchase remains committed. The world probes were configured for 900 seconds while the surrounding harness runs for 3600 seconds. This supports test-listener expiry as the immediate connection blocker, distinct from the client's normal checkout menu transition. Both world probe constructors now allow an explicitly configured bounded lifetime up to 3600 seconds; their default remains 60 seconds. Coverage verifies the extended window, deadline expiry and rejection of zero, boolean and above-limit values. All 225 tests pass. The running v49 listener remains expired; enabling a fresh one-hour v50 requires the user's normal return to the main menu, then save/ledger backup and restart. No automatic persistent/public server mode is enabled.

### Expanded outfit reload succeeds with active connection (2026-10-30)

v50 ended its one-hour window normally. Later reload showed the original black hoodie/pants rather than the white outfit. Inspection found the profile store's current revision was still from 15:53, before that outfit selection; this established a missing upload rather than a proven decoder/persistence defect. After a fresh verified 14-file save/settings and SQLite backup under captures/backups/20261030-195639, v51 restarted with 54 owned clothing items preserved. The controlled new selection produced three committed profile uploads while the world connection remained unexpired. Following the requested main-menu/reload cycle, the user reports a different selected outfit appears saved and provides a Neighborhood screenshot of the blue Adidas tee and black shorts. v51 records two accepted player snapshots, zero rejected messages and an active connection. This verifies the reported selected outfit's reload result, not the earlier white outfit or every clothing option. No speculative equipment serialization patch or userdata loopback was needed. The unsupported store-entry inventory filter remains a separate compatibility gap and does not negate the successful wardrobe inventory read.

### Bottoms and dress-shoe batch prepared (2026-10-30)

Generalized the private catalog builder to verified TOP, BOTTOMS and SHOES slots, each requiring an existing same-slot native price/tag template and a unique registered product identity. The directory cell is copied from that slot's source category rather than the first top cell; new item tags remove the source category and retain the native slot/eligibility tags. The TOP wrapper preserves the prior API. Coverage verifies bottoms cannot inherit top tags and that missing shoe templates and unreviewed accessory slots are rejected. All 226 tests pass.

The private v5 batch preserves all 95 existing entries and adds 32 shorts, 18 pants/joggers, and 19 dress shoes, for 164 entries and seven directory pages. Prices remain zero. These are matched native clothing/products, not invented model IDs. Live browsing, purchase, equip and reload remain pending a backed-up v52 switch after the user's normal return to the main menu. Native cart limit remains 100; the full 164-item catalog must be purchased in separate carts. Sneaker metadata, accessory tag templates, and missing category artwork remain unfinished; dress shoes must not be presented as restored 2K Shoes sneaker support.

### Formal-shoe category correction and native sneaker preparation (2026-10-30)

v52 displayed the added sections and completed a larger purchase: initial audit found 123 owned items and zero clothing VC deducted. User screenshots show the selected hoodie/shorts equipped and retained after a normal reload. Neighborhood Shoe showed only 2K Generic, but the user's next screenshot showed the purchased dress shoes in Suits, where they belong. The earlier interpretation of a missing-shoe binding bug was incorrect; do not force formal shoes into Neighborhood or repeat that test.

Read-only product-registry comparison with the full 51-item native fallback recovered seven existing sneaker colorways (af1low, supe, tmac3, aj3 and aj12 models, including repeated model names for distinct native colorway IDs). These records had been omitted from the initial clothing-name-only fallback import. Their native product flags have equipment kind 1 and shoe bits A000; formal shoes use kind 3. A separate builder preserves each fallback colorway ID and native tags, verifies embedded product identity, excludes dress-shoe definitions, adds only the Swags browsing category/page binding, and keeps prices zero. No native assets are distributed. Private v6 contains 171 items and eight pages. All 227 tests pass, including retained colorway identity, template immutability and dress-shoe exclusion. Native sneaker display/preview, purchase-request compatibility and equip/reload are not yet verified. Fresh 14-file and SQLite backups under captures/backups/20261030-213944 preserve 135 owned items before v53 browsing test.

### Sneakers purchased; brand organization prepared (2026-10-30)

The user confirms v53 sneakers display and purchase succeeds. Health records one successful checkout with no rejection; ownership increased from 135 to 142, covering the seven new sneaker colorways. Native sneaker equip/reload is still unverified. At the user's request, the private v7 layout splits the sneaker directory into NIKE (Air Force 1: one colorway), ADIDAS (Superstar/T-Mac 3: three), and JORDAN (Air Jordan 3/12: three), preserving all seven native IDs, prices, model metadata and unrelated categories. The generic organization helper requires a complete, unique partition of existing sneaker IDs, rejects unknown/duplicate/incomplete groups, and changes only browsing category tags/layout. All 228 tests pass. Fresh 14-file save/settings and SQLite backup at captures/backups/20261030-214718 preserves 142 owned items. v54 brand browsing and sneaker equip/reload remain live checks; category artwork remains unfinished.

### Installed category-image bindings prepared (2026-10-30)

User confirms organized sneaker sections look good and sneaker equipment works, then requests every category picture be fixed. Existing layout logo_guid values reference store/image/image_store_directory assets not present in the installed manifest. Native clothing product thumbnails use installed store/thumbnails/*.iff resources; sneaker product metadata supplies shoes/win64/thumbnail/*.guid.iff paths, found under the manifest's cdn/store/ namespace. Private v8 assigns an installed representative item thumbnail to all 12 directory cells (including Nike, Adidas, Jordan, all clothing sections and formal categories), preserving category tags and catalog/ownership IDs. This is a pending native directory-image compatibility test; manifest existence alone does not prove logo_guid accepts those thumbnail resources.

The layout validator now accepts narrowly scoped canonical local clothing/shoe thumbnail paths as well as legacy store/image paths, rejecting traversal, remote URLs, unsupported extensions and nested arbitrary paths. A reusable binder requires complete category coverage and installation membership without mutating the original layout. All 230 tests pass. Fresh save/settings and integrity-checked ledger backups at captures/backups/20261030-220042 precede v55 restart to clear the failed image cache. No generated or proprietary art is committed.
