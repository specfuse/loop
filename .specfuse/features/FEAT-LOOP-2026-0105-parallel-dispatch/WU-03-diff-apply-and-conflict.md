---
id: FEAT-LOOP-2026-0105/T03
type: implementation
status: done
attempts: 2
effort: high
planned_cost_usd: 4.00
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
produces_driver_helper:
  - apply_session_diff
duration_seconds: 2062.681
cost_usd: 2.041163
input_tokens: 22
output_tokens: 8864
---

# T03 — a member's diff lands on a moved `HEAD`, or falls back to one serial run

**Objective.** Turn Definition-of-done clause 4 green.

**Context.** `FEAT-LOOP-2026-0105/T03`; decision 2 and the drafter's conflict choice in
`PLAN.md`. Every member's worktree starts from the batch's `HEAD`, but by the time the serial
walk reaches member 2, member 1's squash and the driver's bookkeeping commits have moved
`HEAD`. T01's copy in `specfuse/loop/loop.py` is the simplest that passes the happy path; this unit makes it exact.

- In `apply_session_diff`, capture the member's changes against the batch base, including untracked non-ignored files
  (stage in a scratch index, as `save_attempt_work` does), as a binary diff, and apply it to
  the main tree with `git apply --3way` (or an equivalent that handles renames, deletions,
  binaries and mode changes). Leave nothing staged in the real index that the serial path
  would not have left.
- On a failed apply: restore the main tree to exactly its pre-apply state, emit
  `emit_attempt_outcome(..., "parallel_apply_conflict", usage)` with the session's usage, and
  dispatch the unit serially as attempt 1. At most once per unit per batch; the attempt counter
  and `max_attempts` are untouched by the conflicted session.
- Remove the `unittest.skip` on `TestDiffApply` and implement one case per change kind plus a
  conflict case (two members editing the same line of a file outside both `produces:` lists).

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestDiffApply -b` fails with the
   skip removed on HEAD and passes after.
2. Each change kind (added, modified, deleted, renamed, binary, mode-changed, untracked) of the
   second member is present in its squash commit after the first member's squash moved `HEAD`.
3. The conflict case: the main tree's `git status --porcelain` before and after the failed apply
   are equal; one `parallel_apply_conflict` outcome with non-zero `cost_usd`; the unit then
   ends `done` via a serial dispatch, and its `attempts:` reads 1.

**Do not touch.** Eligibility (T04) — the conflict fixture must reach a conflict without
relying on shared `produces:`; halting (T05); worktree location (T06).

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed). Spawn every new git subprocess
through `child_env_without_pin_marker()`.

**Escalation triggers.** If a change kind cannot be carried by any `git apply` mode, block and
name it rather than dropping it from the assertion.
