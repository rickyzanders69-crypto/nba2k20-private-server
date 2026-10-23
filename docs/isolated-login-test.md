# Isolated login test preparation — October 23, 2026

## Confirmed login boundary

The game decoded the local RESULT-only SUCCESS response (gzip, 35 bytes,
VCFIELDLIST_SIZE=35), then returned session error 6513AD58 because SESSION_KEY
was absent. This matches the nonzero qword check at RVA 1F17785 and failure call
at 1F17799. The temporary URL pointer was restored after the probe.

`python -m server.research_server --missing-session-key` reproduces the response.
It never supplies a key or nested configuration and cannot complete this session
path. This is a deliberately incomplete response, not authentication success.
The default server still returns 501 to POST requests; the two probe flags are
mutually exclusive. Integration tests assert the exact one-record response.

## What follows the missing-key gate

UpdateRequest calls 1EF8290 at 1F178D3 with the response qword and local context.
That routine checks receiver/state, stores inputs at manager+60/+68, replaces a
string buffer at +70, and returns SUCCESS. No signature/key validation was found
within this routine; later validation remains unknown. A nonzero invented value
is therefore only a local experiment candidate, never proof of an authenticated
or complete backend session.

The success continuation can load nested SERVICES (B5017D25), process feature
configuration (7F907735) and other payloads (16380395), and finish through 1CF2EF0.
Reviewed cache paths can save/delete PLS:fc.bin and cf.bin. CRC32(PLS:) is
C453733F, matching the directly inspected physical provider whose root is the
Steam account's 1089350/local folder. TMP: also backs onto that provider via
TMP.BIN. A copied executable or a backup alone does not isolate these writes.

## Lab requirements

The user authorized a separate clone of an existing powered-off Windows VM.
VM artifacts belong under ignored captures/test-lab/, never in Git. Preserve the
source VM. Use a full independent disk clone, new machine identity/MACs and no
writable host shared folders. Keep clipboard and drag/drop disabled. Detach the
source installation ISO from the clone. Record clone configuration checks in
ignored local metadata, without publishing account data or VM disk contents.

Before a success response is sent:

1. Verify the guest can launch the legitimately owned game with suitable graphics.
2. Use guest-local Steam/game data; no writable mapping to host Steam userdata.
3. Run the research listener inside the guest on 127.0.0.1, with game URLs directed
   only to that listener for the experiment.
4. Take a powered-off baseline snapshot of the lab after installing prerequisites.
5. Record bounded request metadata and snapshot cache changes, without logging
   request bodies, account tokens or session credentials.
6. Add response fields incrementally, then identify the first downstream request.

The existing VM has 3D acceleration disabled and 128 MiB video memory. Game
compatibility is unverified. The cloned disk and available project-drive space
must be checked before copying a large game installation. Do not call the lab
ready merely because the VM clone exists. No successful session is authorized
against the host's original save/cache paths as part of this test plan.

## Clone preparation completed

Created and registered `NBA2K20 Research Lab` as a full independent clone under
captures/test-lab/. VBoxManage verified its disk parent was `base` and its UUID
was distinct from the source. Took the powered-off snapshot `Before login
experiments`. Source VM remained powered off with its original 128 MiB VRAM and
3D disabled. The lab alone uses 256 MiB VRAM and 3D enabled; this is configuration,
not a successful graphics/game test.

Detached the source installer ISO from the clone. Configured exactly two read-only
machine shares: NBA2K20Files (original game directory, excluding Steam userdata)
and ResearchFiles (a staged project server/tools copy). VirtualBox reports both
as readonly. Clipboard, file clipboard transfers and drag-and-drop are disabled.
Guest Additions must be present for the shares/graphics to work; this is unverified.
The approximately 105 GB game exceeds the remaining project-drive capacity, so
no second complete game copy was attempted. Read-only shared-file execution and
Steam entitlement inside the guest remain untested. The clone has not been booted.
Do not send a complete success response until guest-local persistence is verified.
