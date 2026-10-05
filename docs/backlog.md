# First shared tasks

The active task list lives in [GitHub issues](https://github.com/rickyzanders69-crypto/nba2k20-private-server/issues).
Use issues for assignments, dependencies, and status. This table is a starting reference;
see [the roadmap](roadmap.md) for milestone gates.

Choose owners together; no tasks are assigned yet.

| Task | Done when | Dependency |
| --- | --- | --- |
| Record the PC game build and failed MyCAREER attempt | An attempt record includes build, steps, exact error, and timing | None |
| Collect baseline and attempt metadata | Local captures and reports exist; reviewed findings cite frames | Attempt recorded |
| Corroborate candidate endpoints | Repeatable traffic and process evidence support attribution | Metadata collected |
| Validate export on a real capture | TShark export succeeds and report matches manual inspection | Local capture and TShark |
| Add synthetic protocol fixtures | Request framing and expected responses are supported by evidence | Protocol observations |
| Implement the first loopback exchange | Fixture tests pass and limits are documented | Verified fixture |
| Investigate MyPARK entry behavior | Separate attempt records explain the observed entry flow | Available game UI |

Suggested split: one person records game behavior and captures; the other validates
the metadata tools and reviews findings. Switch roles for review. Neither role needs
to guess server behavior while protocol evidence is missing.
