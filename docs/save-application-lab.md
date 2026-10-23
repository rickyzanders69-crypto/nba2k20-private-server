# Save application lab preparation

Status: native profile decoding passed under the staging guard. Full sync,
profile application and persistence have not been tested in an isolated guest.
Do not remove the guard from the normal host test as a substitute for isolation.

## What is prepared

The existing `NBA2K20 Research Lab` VM is separate from `LOL 10`
and stored under ignored project captures. The VM configuration has read-only
shares for the installed game and research files. Clipboard and drag/drop are
disabled. Its current configuration has 3D acceleration disabled; a new headless boot check reached the Windows logo. Guest login,
game launch and graphics compatibility remain unverified. No VM configuration
or original installation change was made during this preparation.

A closed-game backup must finish with `verified: true` before staging. Steam or
other background writes can invalidate a backup even after the game exits. A
failed backup is not a rollback checkpoint and must never be labeled verified.

`tools/scripts/prepare_save_lab.py` copies only backed-up remote saves and game
settings into a new ignored lab folder. It validates source and destination
SHA-256 values and refuses replacement. It excludes the large local caches and
Steam cloud bookkeeping. This is a guest-copy source, not active save isolation.
Run from the repository after closing the game:

```powershell
python -m tools.scripts.prepare_save_lab captures/backups/VERIFIED_BACKUP captures/test-lab/research-files/NEW_SAVE_SEED
```

The arguments must refer to a real verified backup and a new destination.
Save files and the generated `manifest.local.json` must stay out of Git.

## Before allowing normal sync

1. Boot the research clone and establish a reproducible guest snapshot. Confirm
   the guest has independent writable disks and both host shares stay read-only.
2. Install/copy the owned game into guest storage as needed and confirm legitimate
   Steam launch works. Do not enable cloud synchronization into the normal host
   save environment. Guest Steam/account interaction may require the owner.
3. Copy staged saves into guest-local locations. Validate native filesystem and
   platform save destinations, including already-open handles and Steam-mediated
   writes. A changed PLS pointer alone is insufficient.
4. Run the already-passing guarded profile decode in the guest. Then take a fresh
   snapshot/backup before enabling staging/application there.
5. Observe complete sync, MyCAREER entry, save/reload and a before/after write
   inventory. Only those results can establish the next milestones.

The host game is left closed during backup preparation. No full sync was enabled
and no test save area is described as isolated until those checks are complete.


## October 23 preparation results

The first closed-game backup failed its stability check and remains uncertified.
A retry passed: 15 files, 6194965940 bytes. From that verified backup, the staging
tool copied 11 remote/settings files totaling 3875982 bytes and independently
verified their hashes. Exact local paths and hashes remain in ignored manifests.
The large cache files remain in the full backup, not the small guest save seed.

A new powered-off research-clone snapshot was taken before boot. The clone then
started headlessly; an early display capture showed the Windows boot logo, with
no guest readiness properties yet. The original LOL 10 VM was not changed.
This result does not certify successful guest login or game compatibility.


## Guest boot blocker confirmed

The follow-up display reached an Install Windows dialog: Windows installation
cannot proceed because the computer restarted unexpectedly or encountered an
unexpected error. This is an incomplete/erroring guest installation, not a
verified NBA2K20 failure. No game was launched inside the guest. The research
clone was saved in its current state rather than force powered off. The pre-test
snapshot remains available. Guest Windows repair or a replacement isolated
Windows installation is needed before normal sync/application testing there.
No unattended registry repair or Windows reinstall was attempted.
