---
id: FEAT-LOOP-2026-0255/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - specfuse/loop/release_milestone.py
  - tests/test_release_milestone.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T16:35:53.907937+00:00
duration_seconds: 73.691
cost_usd: 0.305485
input_tokens: 12
output_tokens: 6787
---

# T06 — the dry run previews the milestone changes; nothing shipped creates no milestone

**Objective.** Discharge follow-ups #3709 and #3710 from the first close (`not_met`): the dry
run prints what it would change to milestones and gives reasons on every candidate line
(clause 1), and a test pins that a release which shipped nothing creates no `vX.Y.Z`
milestone (clause 3 as now worded).

**Context.** `FEAT-LOOP-2026-0255/T06`; GATE-01.md clauses 1 and 3; `FOLLOW-UPS.md` history in
issues #3709 and #3710. In `specfuse/loop/release_milestone.py`:

- `list_candidates` (the dry run) reads no milestones, so it never says that it would create
  `vX.Y.Z`, close it, or create `vX.(Y+1).0`. Make it read
  `repos/{repo}/milestones?state=all` through `_paged` (a read) and print, using the same
  decisions `apply_release` makes, one line per change: `would create milestone vX.Y.Z`
  (absent and something shipped), `would close milestone vX.Y.Z` (it would exist and is not
  closed), `would create milestone vX.(Y+1).0` (no open `vX.Y.Z` milestone and none of that
  title). Factor the decisions into a helper both functions call, so the preview cannot drift
  from the run. Still no write call.
- `tag_issue` prints `ok #N: already on vX.Y.Z` without the reasons; append ` (<reasons>)` as
  every other candidate line does, in both modes.
- Clause 3 now reads "created if absent and at least one issue shipped": `apply_release`
  already behaves so (the generator's rule, PLAN.md decision 1). Do not change that
  behaviour; pin it with a test.

Both `produces` paths exist already (T01/T05); this unit edits them, it creates neither.

**Acceptance criteria.**

1. New tests fail on HEAD and pass after: in `TestWrites`,
   `test_dry_run_previews_milestone_changes` asserts that `--dry-run` against a stub with no
   `vX.Y.Z` milestone and one shipped issue prints `would create milestone v0.2.0`,
   `would close milestone v0.2.0` and `would create milestone v0.3.0`, and that the stub
   recorded no POST or PATCH; `test_dry_run_already_tagged_line_has_reasons` asserts the
   `ok #N: already on v0.2.0` line ends with that issue's reasons.
2. `TestWrites.test_nothing_shipped_creates_no_release_milestone` asserts that when every
   candidate is skipped, no `v0.2.0` milestone is created, nothing is closed, and the summary
   says `0 shipped`. (It may pass on HEAD: it pins existing behaviour.)
3. `test_dry_run_reports_what_is_already_there` and every other existing test still pass
   unchanged, or are updated only for the added reasons suffix.
4. `python3 -m unittest tests.test_release_milestone -b` passes.

**Do not touch.** `GATE-01.md`, the workflow, `feature_tracking.py`, the skills, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If previewing the milestone changes would need a write call or a
second GitHub read path that `apply_release` does not share, block and say why.
