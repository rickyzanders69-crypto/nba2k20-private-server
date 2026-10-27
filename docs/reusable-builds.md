# Reusable MyPLAYER builds

The user requires all builds to remain usable. Scope includes every position,
body type and archetype, plus recovery of the temporary Finisher entry after
failed career registration. No build-name whitelist should control registration.

## Observed October 24

The file list shows the original Pelicans Slasher career on the left and two
builder templates on the right. Finisher displays a padlock-shaped icon. Selecting
it opens a menu with Test Build enabled and Edit Build disabled. The icon was
initially misidentified as a lock indicator; see the correction below. The disabled
Edit Build action is separately observed. No new
Finisher career was visible in the supplied list. A registration response alone
did not establish a complete save.

Do not hide the icon and claim success, clear an unidentified player-data bit,
delete the template, or silently replace the original career. Build-template
editing/reuse must preserve independent career identities and established save
state. Server registration retry changes alone have not removed this client UI
restriction.

## Read-only native leads

CAREER_CREATOR::SaveBuilderSettingsToCareerModeBuilds is at RVA 49D0A0. It uses
the selected builder slot at creator +E9C, record stride E18, and the builder
collection's count byte +8CF0. Getter 111FE60 resolves the collection. The two
records and count were sampled read-only. Various flags differ between these
different builds; no flag has yet been proven to control the lock.

Native setup copies player/appearance data, preserves an existing word at +F4,
and updates record metadata. This routine is a lead for following template
state transitions, not a reviewed unlock implementation. The exact Edit Build
localization resolves to keys 2B2F4FEE and D52B13B7 in the recorded language
resource; no direct immediate references were found in the sampled code.

Acceptance: an existing template remains testable and can be edited or safely
reused for a separate new career; failed registration cannot strand it locked;
editing a template must not silently change an existing career's build; two
identical templates/careers remain distinct; all relevant changes survive a
normal close/reopen. None of these edit/reuse fixes is claimed complete yet.

## Confirmed icon correction, October 25

The picture is the selected Takeover badge, not a lock-state indicator.
Native builder-list image handler at 411F8A selects the builder record, calls
A22230 -> 1133670 (CAREERMODE_PROGRESSION::GetTakeoverArchetype), then CD69E0
to resolve its image through the Takeover asset table at 26C25A8.

Read-only sampling found Slasher template Takeover type 1 and Finisher type 5.
The native TAKEOVER_ARCHETYPE names at 2098090 enumerate 0 SPOT_UP_SHOOTER,
1 SLASHER, 2 SHOT_CREATOR, 3 PLAYMAKER, 4 POST_SCORER, 5 LOCKDOWN_DEFENDER,
6 RIM_PROTECTOR, 7 GLASS_CLEANER, 8 DEFAULT. Their corresponding image IDs
sampled as 90B2C601 (Slasher) and 3436B560 (Lockdown Defender).

This establishes why the two templates show different pictures. Do not change
the selected Takeover or remove its badge as an alleged unlock. Earlier notes
that called the icon a lock or linked it to registration failures were incorrect.
The actual disabled Edit Build permission and unfinished career creation remain
unresolved and must be investigated independently. No native lock bit has been
identified or changed.

Latest cosmetic requirement: remove the padlock-shaped graphic with no replacement,
for any build displaying it. Preserve the selected Takeover and all abilities.
This request supersedes earlier suggestions to keep the badge or replace it with
a shield. It has not been implemented. See the October 25 break checkpoint for
the separate Max MyPLAYER requirement and resume priorities.

October 26: the user successfully opened Edit Build on the same Finisher and
reached Choose Your Takeover. After retaining Lockdown Defender, career creation
reached the hub with successful registration responses. Thus the prior disabled
Edit Build state is not a persistent archetype-specific restriction. The
padlock graphic remains the Takeover badge; cosmetic removal is still pending.

Later October 26: runtime cosmetic suppression is implemented and the Finisher
file-list artwork is visually absent while other build icons remain present.
Edit Build subsequently opened Choose Your Takeover successfully. Its grey
unselected text had been misread as disabled; no permission patch was applied.
The user also confirmed the picture is blank on the takeover-selection screen.
See cosmetic-padlock.md for guards, restoration and remaining UI checks.
