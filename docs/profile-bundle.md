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

## User-data section registration and schema map

Download construction at 256E81..256EC0 registers section 01B49992 with bundle
manager F07F60, destination extent 461C8, and static descriptor table 3308480.
The supplied schema is a direct array, not a container whose +18 always points
to children. An initial container interpretation found null and was rejected;
walking the actual array resolves the layout. The array terminates after 237
entries at stride 80. Stored offsets span 0 through 461C4 within the supplied
461C8 extent. These are in-memory destination offsets, not file offsets or wire
lengths. Bounded inspection read the static table only, not the destination.

`userdata-schema-metadata.json` records top-level indices, handler RVAs and
memory offsets. It contains no profile values, names, identity or save payload.
The map is build-specific research metadata, not a complete encoder/decoder.

F07F60 installs generic descriptor callbacks F12DA0, EA2400 and F13FA0. Nested
handler F12DA0 follows the current field descriptor's child pointer at +18,
walks child entries at stride 80 and calls their function with an adjusted data
address. Top-level leaf thunk 302A90 goes through E50390 to F130F0; nested thunk
302AC0 goes to F12DA0. Other handlers, including 3A60E0, still need review before
wire widths or optional/repeated semantics can be assigned. These addresses are
code-derived, not proof of successful serialization.

The bundle reader compares descriptor+08 with the configured section ID at
F28495..F284A4. The offline inspector now reports that ID as metadata, covered
by the existing synthetic-bundle test. It still does not claim valid sections,
checksums, transformations or game compatibility. All 36 tests pass. No network
response, profile load, transfer or runtime write was made during this pass.

## Bit-packed leaf primitives

Top-level scalar thunk 302A90 -> E50390 -> F130F0 dispatches on descriptor+34
(type code). Reviewed branches read descriptor+78 for a source bit shift and
+79 for an explicit bit width; zero width selects a branch-specific default.
Some branches sign-extend or mask values, while others split wide values.
The full type dispatch and non-scalar handlers remain unresolved.

F134DF invokes bit writer 1D52350. That writer branches on stream+49: nonzero
appends fields most-significant-bit first, while zero emits the low bits first.
Widths above 57 are split into two calls with order dependent on that setting.
This confirms two modes, not which mode is active for this profile section.

Added offline `profile_bits.pack_unsigned` and `unpack_unsigned`, requiring an
explicit `bit_order="msb"` or `"lsb"`. These implement only bounded unsigned
1..64-bit primitives. Fixed byte vectors check cross-byte packing, byte order,
64-bit values and malformed inputs independently of round-trip equality. They
do not encode a userdata section, choose a type, infer signed conversion or
reproduce section transforms. All 40 repository tests pass.

Enriched all 237 static schema metadata entries with raw descriptor type code,
bit-shift byte and bit-width byte after checking their handler/offset against
the saved map. No destination profile memory or saved values were read. Zero
width is not interpreted as a zero-bit field; the handler determines its default.
No game response or save was generated from these primitives.

## Section preflight and checksums

F28260 calls F3DF60 before F28300, so the outer signature/bounds checks alone
are insufficient. The preflight searches section signatures 4C444E42 (BNDL),
matches configured section IDs, and validates payload checksums before unpacking.
The inspector now rejects missing BNDL signatures in declared section records.

At F3E114 the primary checksum covers descriptor+3C plus relative offset +1C,
for length +20, then appends the 22-byte static suffix at 275C498. The complemented
result is compared with descriptor+24. Optional nonempty spans use offset/length
+0C/+10 with checksum +18 and +28/+2C with checksum +30. Handler 1D36D70 uses
initial state FFFFFFFF, reflected byte-table updates and a final complement at
the caller. A read-only comparison of all 256 entries at 2AC5240 matches the
IEEE CRC-32 table generated using polynomial EDB88320. Thus incremental standard
CRC-32 over payload followed by the fixed suffix matches this reviewed path.
This is error detection, not proof of profile authenticity or semantic validity.

`inspect_profile_bundle(..., verify_checksums=True)` checks the three reviewed
span classes, returning only presence/success metadata. Defaults still provide
partial structure inspection. Bounds checks apply before every checksum read.
Tests cover corrupted primary and auxiliary checksums, invalid section signatures
and auxiliary overruns; all 43 repository tests pass. These use synthetic bytes,
not game saves, and do not establish game acceptance of a generated bundle.

The inspected unpack branch also creates a bit stream whose order comes from a
queried stream-interface flag. This does not yet establish the active userdata
mode. Full type dispatch, stream selection, transforms and section semantics
remain unresolved; no success profile response was sent in this pass.

## Preserved local UserData decoded and candidate prepared

Read-only inspection of the preserved closed-game backup found no plain BNH
signature in the three complete cache containers. Remote UserData, Settings and
UserDataTattoos instead begin EBNH. No gzip/zlib stream was recognized within the
first 4096 bytes of those three files; that bounded check alone says nothing
about other compression formats.

E50830 recognizes EBNH, skips its eight-byte wrapper, initializes its cipher
using executable-local static material and decrypts complete eight-byte blocks
through 1D84DC0. The reviewed block routine uses big-endian words and Blowfish
rounds. A private offline implementation using the executable's static tables
passed the standard zero-key/zero-block vector before inspecting the backups.
No cipher material or profile bytes are included in repository outputs.

The preserved local UserData decoded into a 101920-byte BNH bundle with one
section 1FFD2365; all reviewed checksums passed. Settings and UserDataTattoos also
decoded and passed, with different section IDs. These are local-format checks,
not validation by the online sync consumer. Only counts/section IDs were emitted.

Local registration 11702FA..1170314 uses section 1FFD2365, type CDBD175E,
extent 461C8 and schema 3308480. Online registration 256E81..256EC0 uses section
01B49992 with the same type, extent and schema. This supports a controlled
relabeling experiment; it does not prove that all caller context, version checks
or online semantics agree.

Added prepare_userdata_candidate(decoded_local_bundle), which requires exactly
one source userdata section and valid reviewed checksums, copies its bytes and
changes only descriptor+08 to the online registration ID. Tests independently
assert the exact changed bytes, input preservation, checksum validation and
rejection of other sections/corruption. All 45 tests pass.

A candidate derived from the preserved UserData was created only under ignored
captures/profile-candidates/. Its checksums still pass and Git exclusion was
verified. It was not uploaded, served, loaded or written to a save location.
The source backup and original game installation were not modified. This is the
first checksum-validated candidate based on existing local data; next is matching
the download route's raw/binary framing and metadata before a live test.

## Prepared synthetic download framing test

Code-derived content metadata is now better identified: internal 6E51AFBB
matches CRC-32(CONTENT_SIZE) and B772F832 matches CRC-32(CONTENT_ID). The
userdata enumeration callback copies wire 38144069/CAB9AB81 into those fields,
respectively. This supports size/ID semantics; it does not identify their wire
text names. The synthetic probe assigns its own record ID 1 and announces only
the length of its deliberately invalid byte payload, never the private candidate.

Download starter 16366F0 configures callbacks 1636E90 and 1636F80. The former
copies raw bytes into a bounded destination (or a stream), reduces remaining
capacity and returns E9E0D730 on truncation. The latter calls the consumer and
can reject success when expected bytes were not supplied. Header callback
1F067E0 reads VCFIELDLIST_SIZE into request+140 for binary format B6C95773.
The exact receive split is still not demonstrated by a live download.

Added profile_download_probe.py: a synthetic enumeration response and proposed
gzip RESULT metadata prefix followed by invalid, non-bundle bytes. Content-Length
covers both; VCFIELDLIST_SIZE covers only metadata. There is no HTTP
Content-Encoding. No profile input is accepted. A three-entry routing fixture
includes account, enumeration and download; upload/deletion are not advertised.
Tests independently verify record IDs, size/ID values, prefix boundary, decoded
RESULT and the invalid payload. All 48 repository tests pass.

An ignored build-specific harness is prepared for a fresh-session routing test,
with existing restoration guards. It does not read the private profile candidate.
The expected useful result is downstream download dispatch and an invalid-bundle
rejection, not successful sync. Whether the client selects download from this
metadata, and whether the proposed prefix/stream split is correct, remain to be
observed. A normal game exit is needed to install the new catalog. Real-profile
consumption remains deferred until framing and write destinations are resolved.

## Live synthetic download reached bundle rejection — October 23, 2026

Fresh launch accepted the 225-byte gzip session/catalog reply and installed the
account/enumerate/download routing set. It then automatically sent account,
enumeration and download POSTs. Enumeration supplied count 1, content size 29
and synthetic content ID 1. Two observed download responses each contained a
35-byte gzip RESULT prefix plus 29 deliberately invalid bytes: Content-Length
64, VCFIELDLIST_SIZE 35, no HTTP Content-Encoding. No real profile candidate was
read or served by this harness.

After completion, bounded read-only frontend inspection reports error 8AF724B8
and detail BE291E3C. Reviewed UnpackDownloadedUserData code maps bundle reader
failure to 8AF724B8 at 257171. Together with the automatic download POST and
non-bundle payload, this supports the intended framing reaching the unpack
failure path. It does not demonstrate checksum-validated profile acceptance,
full sync completion or MyCAREER entry. The early DOWNLOAD_PHASE snapshot showed
SUCCESS before the final consumer completed; use the later snapshot for outcome.

Final account state remained 2, controller state 3/status 0, security-session
error 0, pending request absent and synthetic session installed. Both temporary
URL and PLS-root pointers were restored and verified. No install bytes, TLS,
DNS or firewall settings were changed; partial PLS routing still does not
isolate already-open save handles or other providers.

Next: trace the download registration destination and application/commit path
before serving the real candidate. A valid bundle can reach profile writes that
the deliberately invalid bytes did not, so this test does not establish safe
write isolation for that next step. No further user Connect attempt is needed.
