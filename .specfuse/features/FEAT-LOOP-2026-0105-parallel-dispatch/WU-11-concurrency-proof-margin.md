---
id: FEAT-LOOP-2026-0105/T11
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.00
produces:
  - tests/test_parallel_dispatch_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T23:53:59.801416+00:00
duration_seconds: 2584.7
cost_usd: 0.289123
input_tokens: 2
output_tokens: 83
---

# T11 — the concurrency proof has room for the batch's own overhead

**Objective.** Keep Definition-of-done clause 2 proven without the result depending on machine
load. Inserted after T10's fix still failed one run in three on the operator's machine.

**Context.** `FEAT-LOOP-2026-0105/T11`. This unit edits `tests/test_parallel_dispatch_oracle.py`
only; no source file changes. Since T10,
`TestConcurrentSessions.test_three_units_run_at_once_and_land_one_at_a_time` runs the fixture
serially and batched with 2 s sessions and asserts batched wall < 0.75 × serial wall. Measured
at load average about 54: serial 6.85 s (under 1 s of overhead), batched 5.15 s (about 3 s of
overhead: three worktree adds and removes, three diff applies). The batch's extra overhead
nearly equals the 1.5 s per unit it saves at 2 s, so the assertion missed by 0.01 s.

- Give this test (both of its runs) a session length of 5 seconds through a constant local to
  the test or the class. Leave `_SESSION_SECONDS` and every other test that reads it
  unchanged (`TestObservable` reads it).
- Keep the serial comparison, the 0.75 ratio, and every other assertion in the test as they
  are.

**Acceptance criteria.**

1. With the batched run forced serial (`accepts_cwd=False`), the ratio assertion fails. Show it
   in the RESULT notes (a temporary local edit, not committed).
2. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
   five times in a row in-session; report each run's batched and serial wall times in the
   RESULT notes.

Red-test exempt: the defect is load-dependent and cannot be made to fail deterministically on
HEAD; AC 1 is the falsifiable check that the proof was not weakened.

**Do not touch.** Any file under `specfuse/`; any other test's assertions or timings.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If any of the five runs fails with 5 s sessions, block and report every
run's timings rather than lengthening further or changing the ratio.
