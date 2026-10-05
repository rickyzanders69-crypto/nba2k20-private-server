# Working together

Start with README.md, docs/progress.md, and docs/setup.md. This is a research project;
game compatibility is not established yet.

The shared default branch is `main`. GitHub issues track owners and dependencies;
docs/roadmap.md defines the milestones and update policy.

## Shared workflow

1. Pick an item from docs/backlog.md and open an issue describing the expected result.
2. Assign one owner so you do not duplicate work. Each person uses their own checkout.
3. Create a branch from the latest shared default branch, for example `research/career-attempt-001`.
4. Keep one experiment or change per branch. Record observations separately from hypotheses.
5. Run `python -m unittest discover -s tests -v` for tool changes.
6. Review `git diff --cached` before committing. Keep raw captures, personal reports,
   credentials, game files, and saves out of Git.
7. Push the branch and open a pull request. The other person reviews the evidence,
   tests, and limitations before merging.

At each useful milestone, update the affected files in place, record the result in
docs/progress.md, and push the reviewed changes. Link the commit or pull request from
the issue and close it only when its completion criteria are met.

Do not work simultaneously in a single shared folder. Share reviewed findings and
synthetic fixtures through Git; keep original evidence locally. If private evidence
must be shared, agree on a separate private channel and inspect it first.

## Research records

Use docs/attempt-template.md for each attempt, saved under ignored captures/.
Published findings should cite attempt IDs and frame references without exposing
account details. Capture traffic is a candidate until game attribution is corroborated.
An issue or pull request should say what was observed, what is inferred, and what is
still untested. Do not claim MyCAREER or MyPARK support without a reproducible game test.

## Installation safety

Keep development in this repository. Do not replace original game files, alter saves,
or change system routing as part of the current evidence milestone. Any future game
experiment should document its exact scope, recovery steps, and expected result first.
