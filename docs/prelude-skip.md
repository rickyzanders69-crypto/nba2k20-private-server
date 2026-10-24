# Skip intro games and choose an NBA team

Goal: offer an optional new-career path that skips prelude games, opens the
NBA team picker and initializes the first regular season through native code.
It is not an arbitrary mid-game teleport or a fabricated completed-game result.

## Confirmed in owned PC build 5023733

The English resource includes the exact prompt: Would you like to skip the intro
to your MyCAREER and go directly to the NBA? Its grouped-index key is 8ECBDE37
(resource byte offset 49F648; index 60 hex, string region 10B420 hex).
Read-only live code at 47D41A selects that key and calls confirmation B08030.
The surrounding career-start function begins at 47D310. It checks mode helper
73C9A0 == 1, primary userdata presence, primary DWORD +27C1C nonzero, helper
73D4B0 == 0, and config B36083E1 false before offering the prompt. Other setup
state is involved; these conditions alone are not a demonstrated skip operation.

Static userdata descriptor 20 at schema 3308480 has memory offset 27C1C and
field hash D34358D1, matching CRC32 of CanSkipPreludeStory. This confirms the
field identity rather than inferring it only from a nearby string. A bounded
read of the current profile showed this eligibility field already nonzero.
Native code D8EB81 can set it and request userdata saving; its full triggering
conditions have not yet been established. No value was patched.

The build also includes NBA2K20_SKIPPED_PRELUDE_TEAM_PICKER (CRC32 B261AADA),
SkippedPrelude, ContractVC_SkippedPrelude and ContractMinutes_SkippedPrelude.
These establish an existing skip/team/contract path; its full transition and
season initialization have not yet been traced or tested.

## Next controlled test

Preserve the current career. Return through the game's normal menu flow and
start another career/build, checking for the native skip-intro question. If it
appears, choose the skip and inspect the team picker, contract and first-season
schedule. Do not overwrite/delete the current career or mark intro games won.
The local backend must be available while testing save-related operations.

For the server build, prefer this native optional path over direct edits to
team IDs, schedule dates or story completion. A general new-profile eligibility
setting requires verified bundle serialization and a separate backed-up test;
the memory offset above is not a wire offset. Mid-career skipping and successful
first-season save/reload remain unverified.


## Requested server experience and completion gates

Build player -> skip all intro scenes/games and draft -> select NBA team ->
begin rookie season. Preserve an optional story route only if it does not block
this direct route. This is a requested feature, not a shipped compatibility claim.

A read-only inspection now reports CanSkipPreludeStory, start-mode predicate and
73D4B0 blocker separately. Live samples passed all three; config and prompt
execution are not fully sampled. CareerMode_Setup D8E250 consumes the prompt's
setup flag at argument +40, changes initialization and invokes additional setup.
Changing a scene identifier alone cannot establish a valid rookie-season save.

Acceptance requires: native skip prompt appears for a separate new career;
team picker lists NBA teams; chosen team matches roster and contract; first
season has a valid schedule; normal save completes; after game/server restart,
the same career resumes with that team and progression. No overwrite/deletion of
the current career, fabricated game outcome, or claim of error-free saves.

Host-test checkpoint: disk backup verified 15 files / 6194967012 bytes before
normal game exit. This preserves files already written to disk, not an in-memory
mid-game checkpoint. Temporary routing pointers were restored and verified.
