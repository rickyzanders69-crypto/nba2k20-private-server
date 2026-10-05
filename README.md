# NBA 2K20 Private Server Research

Research project to investigate whether a locally hosted backend can restore private MyCAREER and MyPARK functionality. This is an initial research scaffold; no working server or verified protocol is included yet.

## First milestone

1. Record the game version and reproduce the failed MyCAREER connection.
2. Identify DNS queries and outbound endpoints during that attempt.
3. Document the observed authentication, session, and profile flow.
4. Build minimal local responses based on evidence.
5. Test whether MyCAREER passes the initial server check.

## Project structure

- `docs/`: research notes, endpoint inventory, packet notes, and architecture.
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

The `research/network-capture` branch is intended for the first network observations. Begin with `docs/research-notes.md` and `docs/endpoints.md`.