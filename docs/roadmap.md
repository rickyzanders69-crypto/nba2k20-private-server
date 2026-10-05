# Project roadmap

Use [GitHub issues](https://github.com/rickyzanders69-crypto/nba2k20-private-server/issues)
for task ownership and [milestones](https://github.com/rickyzanders69-crypto/nba2k20-private-server/milestones)
for completion. No due dates or owners are assumed. This roadmap describes research
gates, not promised game compatibility.

| Milestone | Work | Completion gate |
| --- | --- | --- |
| 1 — Capture and reproduce | Record PC build and MyCAREER/MyPARK entry behavior; validate tools; collect baseline and attempt metadata | Reproducible attempt records and reviewed evidence exist; export behavior is checked on a real capture |
| 2 — Verify the protocol | Corroborate candidate endpoints; document exchanges; create synthetic fixtures | Each implemented exchange has evidence-backed framing and expected behavior; remaining uncertainty is explicit |
| 3 — Local compatibility experiments | Implement a verified loopback exchange; define session, persistence, and lobby experiments | Fixture tests and documented game experiments support each compatibility claim |

Milestone 3 is an initial compatibility investigation. Full MyPARK gameplay may need
additional milestones for synchronization, session lifecycle, and persistence once the
actual protocol is understood. Successful local fixture tests alone do not prove either
game mode works.

## Labels

- `area: tooling`, `area: mycareer`, `area: mypark`, `area: protocol`: affected part.
- `type: research`, `type: implementation`: expected kind of work.
- `status: ready`: prerequisites are available; someone can pick up the task.
- `status: blocked`: evidence or another task is needed first.

Assign yourself before starting. When a prerequisite is complete, review dependent
issues and update their status labels. Close an issue only when its completion criteria
are met, citing the relevant commit or pull request and reviewed evidence.

## File ownership by purpose

| Location | Contents |
| --- | --- |
| README.md | Current status and links to project entry points |
| CONTRIBUTING.md | Shared workflow and review conventions |
| docs/setup.md | Reproducible tool and capture setup |
| docs/progress.md | Inventory, verified results, limitations, and dated milestones |
| docs/endpoints.md | Reviewed endpoint observations with evidence references |
| docs/packet-notes.md | Verified exchange order and framing notes |
| docs/research-notes.md | Reviewed experiment findings and hypotheses |
| tools/scripts/ | Offline evidence tooling |
| tests/ | Synthetic tool tests and future verified protocol fixtures |
| server/ | Future service code justified by evidence |
| configs/ | Non-secret example configuration |
| captures/ | Ignored local evidence and reports; never a shared source of truth |

## Update policy

At each useful milestone, update or replace affected project files rather than leaving
stale parallel copies. Record confirmed results, tests, limitations, and the next gate
in docs/progress.md; update the README status and relevant issues. Commit and push
reviewed changes so both collaborators receive them. Use pull requests for normal
collaborative changes. Raw evidence, credentials, and game files remain excluded.
