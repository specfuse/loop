---
id: FEAT-LOOP-2026-0105/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
produces_driver_helper:
  - sweep_session_worktrees
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T06:40:57.852009+00:00
duration_seconds: 980.995
cost_usd: 0.691997
input_tokens: 6
output_tokens: 1698
---

# T06 — session worktrees live outside the tree and never outlive a run

**Objective.** Turn Definition-of-done clause 7 green.

**Context.** `FEAT-LOOP-2026-0105/T06`; the drafter's worktree-location choice in `PLAN.md`.
The bug lane leaked worktrees (#3420); `specfuse/agent/worktree.py` (`item_worktree`,
`_retire`, `_remove_worktree`) is its lifecycle. Reuse what fits; where it does not (it
creates branches, and this feature must create none), say why in the RESULT's notes.

- In `specfuse/loop/loop.py`, create each member's worktree with `git worktree add --detach` under
  `$(git rev-parse --git-common-dir)/specfuse-sessions/<run-id>/<WU slug>`, so the main tree's
  untracked and ignored snapshots (`untracked_paths`, `ignored_paths`) never list it.
- Remove it (`git worktree remove --force`, then `git worktree prune`) on every exit from a
  batch: pass, fail, conflict, block, budget halt and exceptions. A `try/finally` around the
  batch, not per-branch cleanup.
- At driver start-up (`sweep_session_worktrees`), after the lock is taken (so no live driver owns them), remove every
  worktree under `specfuse-sessions/` and print one line per removal.
- Remove the `unittest.skip` on `TestNoWorktreeOutlivesRun`: after each existing oracle class's
  run, and after a run whose stub raises mid-session, `git worktree list --porcelain` names only
  the main tree, a member's worktree path (read by the stub from its `cwd`) is under
  `git rev-parse --git-common-dir` and absent from the main tree's `git status --porcelain`,
  `git branch --list` is unchanged from the fixture's, and the
  `specfuse-sessions/` directory is empty or absent. Plant a stale worktree, start a run, and
  assert it is gone and named in the output.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestNoWorktreeOutlivesRun -b` fails
   with the skip removed on HEAD and passes after.
2. The stub-raises case leaves no worktree and the run returns non-zero with the exception
   reported, not swallowed.

**Do not touch.** The saved-diff-on-interrupt behaviour (T05); `specfuse/agent/worktree.py`'s
existing behaviour for the bug lane (extend it only additively, if at all).

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed). Spawn every new git subprocess
through `child_env_without_pin_marker()`.

**Escalation triggers.** If the start-up sweep cannot tell this repository's session worktrees
from another tool's under the same directory, block rather than removing an unknown one.
