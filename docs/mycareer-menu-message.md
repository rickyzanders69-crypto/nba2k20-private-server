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

## Remaining work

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
