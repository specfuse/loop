---
id: FEAT-LOOP-2026-0255/T11
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - tests/test_release_milestone.py
  - tests/test_feature_tracking.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T03:59:52.506063+00:00
duration_seconds: 490.752
cost_usd: 0.320789
input_tokens: 10
output_tokens: 4887
---

# T11 — close the fifth close's four proof gaps

**Objective.** Discharge follow-ups #3744, #3745, #3746 and #3747 from the fifth close, and pin
clause 6's narrowed wording, with tests only.

**Context.** `FEAT-LOOP-2026-0255/T11`; `GATE-01.md` clauses 1, 3, 4 and 6 (clause 6 now says an
existing `github_issue:` in PLAN.md is left as is); PLAN.md decision 14. This unit edits the two
existing test files; it changes no production file (red-test-first's test-only exemption: the new
tests pass on HEAD, and their proof is that each fails under its substitution). Read
`RETROSPECTIVE.md` § "Mutation probe" for the substitutions p01, p30, p31, p33, p50, p51, p70, p71
and p72 and the unmodified code's behaviour for each.

Probe as the close does: copy the tree to a temporary directory, apply one substitution to
`specfuse/loop/release_milestone.py` or `specfuse/loop/feature_tracking.py`, run
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` there with a
`git` shim on `PATH` answering `rev-parse --show-toplevel`, and check a test newly fails. Keep the
probe script in a temporary directory; do not commit it.

**Acceptance criteria.** Each new test passes on HEAD.

1. **#3744 (clause 1).** A history whose release commits read
   `chore(release): specfuse-loop X.Y.Z (#N)` is found by the dry run; the test fails under p01
   (`(?:\S+ )?` to `(?:\w+ )?` in `RELEASE_SUBJECT`).
2. **#3745 (clause 3).** With an open `vX.Y.Z` milestone holding one open issue and nothing
   shipped, the run prints that issue as slipped and closes the milestone; the test fails under
   each of p30, p31 and p33.
3. **#3746 (clause 4).** A `.specfuse/release.yml` setting only `release_name` puts that name and
   the GitHub release URL in the comment and description; the test fails under each of p50 and p51.
4. **#3747 (clause 6).** Open `v1.0.0` and `v0.36.0` milestones put the issue on `v0.36.0`; fails
   under p70. With no open milestone, the roadmap line and `github_issue:` are still written; fails
   under each of p71 and p72. A PLAN.md already carrying a different `github_issue:` keeps it;
   fails when the helper overwrites it.
5. The unit's RESULT notes list each substitution and the test that newly fails under it.
6. `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
   unit's diff touches only the two test files.

**Do not touch.** Any production file, the skills, `GATE-01.md`, `PLAN.md`, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a substitution's survivor shows the unmodified code does not behave as
the clause says, block and name the clause and the substitution: a code defect is the operator's
call, not a test to bend.
