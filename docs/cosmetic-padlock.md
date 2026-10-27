# Cosmetic Takeover padlock suppression

Implemented as an opt-in local client compatibility tool:
`python -m tools.scripts.hide_takeover_padlock PID BASE` inspects without writes.
Add `--apply --backup-manifest PATH` to hide the picture, or `--restore` to undo.
PID and BASE must identify the exact supported running NBA2K20.exe. The default
executable path matches this workstation; `--exe` may select the same verified
build elsewhere. This is not a remote server-side setting.

The effect lasts for the running game process. It must be reapplied after
restart; automatic launcher integration is still pending. It does not patch
the installed executable or redistribute any game asset.

## What changes

The image lookup CD69E0 reads the nine-entry Takeover artwork table at 26C25A8.
Its existing zero-ID branch returns no image without loading an asset. The
tool changes only entry 5, from Lockdown Defender image ID 3436B560 to zero.
Other entries stay identical, including the existing zero default entry.
No takeover enum, attribute, badge, builder, profile or save field is written.

The seven reviewed direct callers pass the returned image to the UI image
binding function and handle a null result. They do not dereference the returned
image as a required gameplay object. This shared lookup is used independently
of build name, position or body type. This suppression is not an Edit Build
permission fix or an ability unlock.

## Guards and reversibility

- Exact executable SHA-256, process executable path and module-base checks.
- Exact reviewed image lookup signature and all nine image IDs verified.
- Apply requires rehashing every file in a verified local backup manifest.
- Only committed, non-executable image memory belonging to this module qualifies.
- A single four-byte write, whole-table readback, and original memory protection
  restoration/readback; a failed write/readback attempts entry rollback.
- Unexpected table state is rejected. Reapplying the desired state is a no-op.
- Explicit restore uses the same guards and returns entry 5 to its original ID.

## Live verification, October 26

A fresh 14-file save/settings backup was verified before applying. Apply,
read-only inspection, restore and reapply all completed with table readback.
The installed executable still matches its original SHA-256.

The game file-list screenshot after reopening MyCAREER shows the Finisher's
image area blank, with the Slasher and 3-Level Scorer pictures still visible.
Selecting Finisher retains the blank area. The existing Finisher—Rockets career
is still listed at overall 85. The grey Edit Build text was initially misread as
disabled. The user subsequently opened it and reached Choose Your Takeover;
no permission patch was needed or applied.

The builder file list and takeover-selection screen are visually verified. The
large and selected small padlock pictures are absent, while Lockdown Defender's
name and description remain. Career attribute and gameplay HUD surfaces still
need direct visual checks; do not claim every
surface verified from the shared lookup alone. Neighborhood, full stat/badge
allowance and game rewards are separate unfinished features.
