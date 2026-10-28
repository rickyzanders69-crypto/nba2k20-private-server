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
