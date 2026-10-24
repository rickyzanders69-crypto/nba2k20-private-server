# NBA 2K20 Private Server Research

Research project for restoring private MyCAREER and MyPARK functionality for an
owned PC copy. Full online connection and playable modes are not restored.

October 24: validated native profile uploads now persist in a single-profile
loopback store. The live test reached the MyCAREER cutscene and MyPLAYER setup.
The optional local name-validation service passed a live test: two responses
completed and the player reached the completed build screen. Gameplay, career save/load and MyPARK
remain unverified. See [the requirements matrix](docs/connection-requirements.md),
[the profile probe setup](docs/profile-probe-server.md), and
[the local profile store](docs/local-profile-store.md).

## Project hub

- [Tracked tasks](https://github.com/rickyzanders69-crypto/nba2k20-private-server/issues)
- [Milestones](https://github.com/rickyzanders69-crypto/nba2k20-private-server/milestones)
- [Roadmap and completion gates](docs/roadmap.md)
- [Setup and capture procedure](docs/setup.md)
- [Confirmed progress and limitations](docs/progress.md)
- [Login builder](docs/login-builder.md), [response checks](docs/login-response.md), and [partial response framing](docs/response-framing.md)
- [Run the loopback research server](docs/research-server.md) — synthetic fixtures only
- [How to contribute](CONTRIBUTING.md)

Current phase: **verify the protocol**. The attempted TCP destination is process-correlated,
and a matching HTTPS `/Session` URL was found in the executable. Login construction, response checks, and partial binary framing are mapped from code; neither MyCAREER nor MyPARK is restored. Start with a ready issue;
leave blocked implementation tasks until their evidence dependencies are satisfied.

## Project structure

- `docs/`: research notes, endpoint inventory, packet notes, and architecture.
- `docs/static-analysis.md`: reviewed read-only executable findings.
- `captures/`: local packet captures (ignored by Git).
- `server/auth/`: authentication and session experiments.
- `server/mycareer/`: career persistence experiments.
- `server/myplayer/`: player profile experiments.
- `server/park/`: Neighborhood and Park experiments.
- `tools/scripts/`: capture analysis and development helpers.
- `configs/`: non-secret example configuration.
- `tests/`: protocol and service tests as behavior is established.

## Handling research data

Do not add game executables, libraries, assets, account credentials, session tokens, private keys, or raw packet captures to commits. Review staged changes before committing. Keep sensitive data in ignored local files and use sanitized examples in documentation.

`main` is the shared default branch. Create a task branch from the latest `main` and
use a pull request for review. The existing `research/network-capture` branch preserves
the initial toolkit checkpoint.

## Start here

For two-person development, read [the contributor guide](CONTRIBUTING.md) and
pick an item from [the shared backlog](docs/backlog.md). GitHub issue and pull request
templates and a Windows test workflow are included in this private GitHub repository.

Read [the inventory and progress](docs/progress.md), then follow [the capture procedure](docs/setup.md).
Python 3.10+ runs the offline evidence analyzer without extra Python packages. TShark is
needed only to export saved packet captures; it is not required for tests or CSV analysis.

```powershell
python -m unittest discover -s tests -v
python tools/scripts/evidence.py --help
```

Generated reports remain in ignored `captures/`. They contain network addresses and
hostnames and require review before sharing. The analyzer never connects to endpoints,
modifies the game, or claims that captured traffic belongs to NBA 2K20.
