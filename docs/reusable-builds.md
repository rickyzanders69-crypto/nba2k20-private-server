# Reusable MyPLAYER builds

The user requires all builds to remain usable. Scope includes every position,
body type and archetype, plus recovery of the temporary Finisher entry after
failed career registration. No build-name whitelist should control registration.

## Observed October 24

The file list shows the original Pelicans Slasher career on the left and two
builder templates on the right. Finisher displays a padlock. Selecting it opens
a menu with Test Build enabled and Edit Build disabled. Thus the lock is an
editing restriction, not proof the Finisher archetype is unsupported. No new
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
