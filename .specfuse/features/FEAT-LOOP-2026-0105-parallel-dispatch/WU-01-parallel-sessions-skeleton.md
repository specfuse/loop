---
id: FEAT-LOOP-2026-0105/T01
type: implementation
status: done
attempts: 1
effort: high
planned_cost_usd: 4.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
produces_driver_helper:
  - resolve_max_parallel_sessions
model: sonnet
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T04:43:55.639319+00:00
duration_seconds: 696.998
cost_usd: 1.108991
input_tokens: 8
output_tokens: 3731
---

# T01 — walking skeleton: a batch's sessions run at once, judged one at a time

**Objective.** Make the gate's `feature_oracle` runnable and turn Definition-of-done clauses 1
and 2 green. This is the tracer bullet: stubs are allowed here only.

**Context.** `FEAT-LOOP-2026-0105/T01`; decisions 2 and 3 in `PLAN.md`; the absent-key table in
`GATE-01.md`.

- Create `tests/test_parallel_dispatch_oracle.py` with one class per clause 1–8:
  `TestOffMeansUnchanged`, `TestConcurrentSessions`, `TestSamePrompt`, `TestDiffApply`,
  `TestEligibility`, `TestHaltFinishesBatch`, `TestNoWorktreeOutlivesRun`, `TestObservable`.
  Every class except the first two carries `@unittest.skip("owned by FEAT-LOOP-2026-0105/Tnn")`
  (T02: same prompt; T03: diff apply; T04: eligibility; T05: halt; T06: worktrees; T07:
  observable). Build the fixture like `tests/test_fix_unit_insertion_e2e.py`: a real
  `loop.run()`, `dispatch` and `verify` patched. The stub `dispatch(wu, failure_note,
  cost_tracking=True, *, cwd=None)` writes `src/<unit>.py` under `cwd`, sleeps, and counts
  concurrent entries under a `threading.Lock`.
- In `specfuse/loop/loop.py`: `resolve_max_parallel_sessions(verification_cfg)` reading
  `defaults.max_parallel_sessions` (default 1), shaped like `resolve_max_parallel`. `dispatch()`
  gains keyword `cwd=None`, passed to its `subprocess.run`. Where the run loop walks `pending`,
  when the setting is above 1, at least two ready units are `implementation`, and the active
  `dispatch` accepts `cwd` (structural check, as `_accepts_gate_file`): create one worktree per
  member from `HEAD` (`git worktree add --detach`), start each member's session in a
  `ThreadPoolExecutor`, and in the serial walk, for attempt 1 of a member, wait for its future,
  copy its worktree changes into the main tree, and pass the stored `(stdout, usage)` through
  `execute_unit_attempt(dispatch_fn=...)`. Remove the worktrees when the batch is done.
  Simplest correct copy is enough here (T03 hardens it); eligibility beyond the type check is
  T04's.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` fails on
   HEAD (the module does not exist) and passes after.
2. `TestConcurrentSessions` asserts from the stub's counter: peak 3 at
   `max_parallel_sessions: 3`, and peak 1 for the same gate at `1` (the positive control); wall
   time under 0.75 × the summed session times; three units `done`; three squash commits in
   plan order, each holding only its unit's `src/<unit>.py`.
3. `TestOffMeansUnchanged` asserts clause 1: with the key absent, and separately with a stub
   that takes no `cwd`, `git worktree list` has one line throughout and no `parallel_batch`
   event exists.

**Do not touch.** Prompt-building parity (T02), conflict handling (T03), eligibility rules and
budget (T04), halting (T05), worktree location and start-up sweep (T06), progress and batch
events (T07), docs (T08). The retry path for attempt 2 and later.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed). Spawn every new git subprocess
through `child_env_without_pin_marker()`.

**Escalation triggers.** If clause 1's event sequence cannot stay identical with the setting
absent, block and name the differing event rather than changing an expected value.
