# Inventory and progress — October 5, 2026

## Confirmed from the local project

- Existing Git repository, branch `research/network-capture`, baseline commit `8f52741`.
- Working tree was clean before this continuation; no remote was configured.
- README, ignore rules, four research documents, capture README, and empty component folders existed.
- No server implementation, packet capture, endpoint observation, configuration, or tests existed.
- The referenced chat available to this session contains only the project path. No earlier technical conclusions were available.
- Original game installation, ownership mechanism, executable version, saves, and connection behavior have not been inspected or tested.

## Work added

An offline metadata export/analyzer and regression tests, plus a repeatable research
procedure. Existing Git history and component folders are preserved. No guessed game
responses or authentication/session implementations were added.

This Windows session encountered Git's ownership guard because the repository was
created under another local account. Git commands use a command-scoped `safe.directory`
exception for this exact project; global trust settings were not changed.

## Assumptions and open questions

The user's PC copy is legitimately owned, as stated in the request. A replacement
backend remains a research objective, not demonstrated compatibility. It is unknown
whether server responses alone can unlock MyCAREER, which authentication dependencies
exist, whether TLS pinning exists, or what Park needs for persistence and synchronization.
The folder names describe intended components, not reverse-engineered interfaces.

## Milestones and evidence gates

1. Record game build, mode attempted, exact error, timestamps, and short baseline/attempt captures.
2. Compare destination metadata and correlate with process connections; repeat observations.
3. Establish request/response framing and state transitions from lawful available evidence.
4. Only then implement a loopback service for a verified exchange and a sanitized protocol fixture.
5. Demonstrate a private MyCAREER session and save round trip on disposable copies.
6. Investigate Park lobby lifecycle, player synchronization, and persistence after the previous gates.

Gate 1 is pending. This toolkit supports it; neither game mode is restored yet.

## Validation in this continuation

All five synthetic regression tests passed using the bundled Python runtime.
TShark was not found on PATH; no real capture export was run. The exporter failure
and file-preservation behavior was tested with a simulated missing executable.
No game launch, network capture, live endpoint request, or game-folder change was made.

## Collaboration checkpoint — October 5, 2026

The project is hosted in a private GitHub repository with `main` as its default branch.
The initial research branch and full commit history were uploaded. Contributor guidance,
issue and pull request templates, and a Windows test workflow are included. PurplePean
was invited; the last verified access state was a pending invitation.

Repository organization adds a project hub, milestone roadmap, area/type/status labels,
and tasks with evidence gates and dependencies. Ownership remains unassigned for the
two collaborators to choose. At useful milestones, affected files will be updated in
place and reviewed changes committed and pushed, following the user's instruction.
This checkpoint changes project organization, not game compatibility.

## UI evidence checkpoint — October 5, 2026

User-supplied screenshots establish the MyCAREER online-required dialog and a subsequent
online-services error code `4b538e50`. Reviewed observations and remaining uncertainty
are recorded in research-notes.md. No network capture accompanied the screenshots;
game build and exact reproduction steps are still needed. Milestone 1 remains open.
