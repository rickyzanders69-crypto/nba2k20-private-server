# MyCAREER entry message investigation

October 24, 2026. Offline, read-only inspection of the recorded build 5023733.
The game stayed closed. This is a located UI resource, not a fixed entry gate.

## Exact message located

The installed plaintext manifest lists english.iff at offset 16806912 with
length 6981724. The corresponding 0A segment is a standard ZIP resource with
one TEXT.VCLOCALIZEDATA member, uncompressed length 9382272 bytes. That member
contains one exact null-terminated UTF-16LE string matching the reported
MyCAREER online-required message, at resource byte offset 7305200 (6F77F0).
This is an offset inside the decompressed language member, not an executable
RVA, localization key, service ID or file offset in the original container.
No game assets or extracted resource bytes are included in Git.

Reproduce from the project folder using the legitimately owned local installation:

```powershell
python -m tools.scripts.find_localized_message "D:\SteamLibrary\steamapps\common\NBA 2K20\0A" --offset 16806912 --length 6981724 --text "You must be online to enter MyCAREER"
```

The locator opens the container read-only, bounds both the segment and selected
member to 32 MiB, rejects duplicate exact member names, and checks complete
UTF-16 strings on even byte boundaries. It extracts no files and reports only
resource size and match offsets. It uses no network, game process or debugger.
The offsets above are build-specific; do not apply them to a different build
without rechecking its manifest. The locator is not a general archive parser.

## Earlier landing-action lead qualified

The AngelScript-bound overlay InputOnline function 579410 calls 678EF0, which
sets action 2 through 93C8C0. That routine writes to an action array at 4A4B448.
A read-side reference at 909C4F is near INGAME_STORY_SCENE_MASTER_ENVIRONMENT
code. This chain has not reached the main menu's online-required dialog and
must not be presented as its rejecting branch. The similarly named career
landing actions are an unconfirmed lead, potentially for later career screens.
No action slot or online-state flag was changed.

## Earlier unresolved mapping (superseded below)

Recover the localization lookup mapping from the resource's serialized index,
then identify the code/script selecting that key. Direct searches for plain
32-bit resource offsets or CRC32 of the English sentence did not identify a
mapping; these negative searches do not establish the real index format.
The string location alone cannot supply a valid backend response or show which
connection prerequisite is missing. No new endpoint was invented.

The previous live run retained a session key through three renewals but still
rejected MyCAREER entry. That result remains the gameplay status. See
session-update-contract.md and connection-requirements.md. All 63 offline tests
pass, including compressed-resource bounds, duplicate member rejection,
embedded-segment handling, exact string boundaries and original-file preservation.


## Lookup ID and exact selecting branches recovered

The recorded language member has 64-byte lookup blocks starting at 60. Each
contains count (1..8), eight fixed uint32 key slots at +4, and eight fixed uint24
character-offset slots at +36. Character offsets address the UTF-16 string
region beginning at 10B420. The final partial block at FA860 has count 1;
the next region at FA8A0 is a different index and must not be parsed as blocks.
Across the first 128257 entries, key order and referenced text bounds validate.
Multiple keys may share a string offset. This describes the observed subset,
not the entire file format or a key-name hashing algorithm.

The exact MyCAREER message maps to key 8741C8BD (block 84320, slot 3). As a
cross-check, the corresponding MyTEAM message maps to 0629B35F. The locator's
optional --index-offset 0x60 --strings-offset 0x10b420 reproduces that mapping.
Raw assets remain ignored; tests use synthetic blocks and text only.

Captured code coherently decodes selecting function 1315540. It loads the
MyCAREER key at 1315720 and 1315838, and passes it to dialog routine B077F0 via
131589A. Both branches first call 13154B0 and select this message when it
returns 1. This is a direct code link to the exact message, stronger than the
previously sampled shared frontend predicate. Runtime selection among those
branches has not yet been observed.

13154B0 returns (!1316390) OR (107A870 != 0). Function 1316390 requires:

- Configuration D32B3F77 false (default argument false).
- Primary userdata present; account state 2; platform user present/state 1.
- Additional library/platform/account predicate 163D840 succeeds.
- Primary userdata DWORD at +28558 is nonzero.

The previous shared predicate 1317F80 checks frontend sync state instead of
this profile field, explaining why that metadata check was insufficient.
107A870 checks account state 4 or the separate UserBan_GetBanType helper
107A7B0, which reads configuration A56D2099 with default 0. These restrictions
are not modified. Exact meaning/names of the configuration IDs are unresolved.

Native USERDATASYNC_PRIVATE::UPLOAD_REQUEST::PerformUpload at 257A20 calls
1637580. On callback SUCCESS, 257C1E writes 1 to job+1C0 userdata's +28558;
its failure path writes 0 at 257CD2. Thus successful upload completion is a
code-derived path to satisfying the profile field; do not patch the field or
return guessed upload success. Other uses include copying this field during
profile application. Upload payload parsing, durable storage, acknowledgement
and reload semantics still need implementation/evidence.

The read-only connection inspector now reports this field as a boolean separately
from the shared predicate and explicitly does not claim the full gate is sampled.
A fresh backed-up live measurement followed. The 240-second no-debug run served
login, account, enumeration, download and one renewal. All shared connection
checks passed, security error was zero, and primary +28558 remained zero. Staging
was still present at the final sample, so this does not establish its value
after profile application. The test restored both routing pointers with readback
and the game closed normally. The verified 15-file backup remains preserved.
No value from the earlier completed-application run was recorded for +28558;
do not retroactively assert that earlier value. Next test must cover completed
application and native upload lifecycle, not repeat unchanged menu clicks.
