# Profile bundle structure research — October 23, 2026

Status: partial code-derived structure and an offline metadata inspector. No
successful downloaded profile or accepted fabricated bundle has been verified.
Offsets apply to the build recorded in static-analysis.md.

## Confirmed download path

USERDATASYNC_PRIVATE::DOWNLOAD_REQUEST::UnpackDownloadedUserData (256FB0)
first runs transfer helper 2577C0. On success it allocates a separate 1 MiB
working buffer and invokes F28260 at 2570D7. Failure later maps to 8AF724B8.
F28260 prepares a reader and calls F28300. Upload preparation uses the converse
bundle helper E7EB90, called at 2574E8, before PerformUpload. These are structured
binary bundles, not JSON and not just field-list RESULT envelopes.

## Reviewed outer layout

| Offset | Observed use |
| --- | --- |
| +00 | Little-endian dword signature 22484E42 (bytes B N H double-quote) |
| +04 | Unsigned length; table end computed as input + 8 + this value |
| +08 | Qword compared with a caller-provided value; semantics unresolved |
| +14 | Word section count |
| +16 | Byte used by a signed branch before a transform helper |
| +17 | Byte affects reader policy; semantics unresolved |
| +18 | First section descriptor |

F28300 checks input pointer alignment to 8 bytes, signature, and declared table
extent against the supplied byte length. It later walks section descriptors.
A descriptor advances by 3C plus its dword at +04. The optional branch beginning
F283A1 uses descriptor+1C as a relative offset from descriptor+3C, +20 as a
length and +38 as a flag. Other branches match section IDs against configured
reader registrations and perform further transforms/validation. Full section
semantics, checksums and required registrations are not implemented here.

## Offline inspection

`tools.scripts.profile_bundle.inspect_profile_bundle(data)` reports only byte
counts, descriptor/payload offsets and a numeric flag. It never extracts,
decompresses, prints or writes profile content. Its 16 MiB ceiling, strict
bounds and minimum header are inspector policy, not a complete reproduction of
the game's acceptance rules. A structurally passing result is explicitly marked
as partial and is not a usable profile. It cannot test memory-pointer alignment.

Tests use synthetic bytes and cover signature, declared bounds, extension and
payload overruns, and suppression of payload content. All 36 repository tests
pass. No user save or backup was opened by this new inspector during development.

## Remaining work

Trace the configured USERDATA bundle section handlers and the connection between
enumeration metadata and download arguments. Do not invent a positive record
count or manufacture a bundle merely to satisfy the outer signature. Preserve
source backups and resolve file destinations before enabling transfers.
