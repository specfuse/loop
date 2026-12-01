---
id: FEAT-LOOP-2026-0105/T10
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
started_at: 2026-12-01T23:33:17.122245+00:00
duration_seconds: 640.453
cost_usd: 0.276151
input_tokens: 6
output_tokens: 1137
---

# T10 — the concurrency proof holds on a loaded machine

**Objective.** Keep Definition-of-done clause 2 proven (three sessions at once, the gate in
under 0.75× the summed time) without the proof depending on machine load. Inserted after the
operator's review run of the oracle failed.

**Context.** `FEAT-LOOP-2026-0105/T10`. This unit edits `tests/test_parallel_dispatch_oracle.py`
only; no source file changes. `TestConcurrentSessions.test_three_units_run_at_once_and_land_one_at_a_time`
asserts `result["wall"] < 0.75 * 3 * _SESSION_SECONDS` (4.5 s). `wall` times the whole
`loop.run()`: start-up, the three 2 s sessions, then judging and committing each member
serially, about 2.6 s of fixed overhead on top of one session. With load average 30–57 it
measured 4.70, 4.56 and 4.78 s (three of four runs failed) while `sessions.peak` was 3, so the
sessions did overlap; the margin, not the parallelism, is what fails.

- Make the wall-clock assertion compare like with like: in the same test, run the same
  fixture once serially (`max_parallel_sessions=1`, same session length) and assert the
  batched run's wall time is under 0.75× the serial run's. The overhead is in both runs, so
  load no longer decides the result. Keep every other assertion in the test unchanged
  (`peak == 3`, statuses, squash order, worktrees, branches).
- If the serial run makes the test too slow (above about 15 s), it may lengthen the sessions
  instead, keeping the ratio at 0.75, as long as AC 2 holds.
- Do not loosen the 0.75 ratio, and do not touch `_SESSION_SECONDS` users other than this
  test (`TestObservable` reads it).

**Acceptance criteria.**

1. The proof still catches serial dispatch: with the batched run forced serial
   (`accepts_cwd=False`, as `TestOffMeansUnchanged` already does), the new assertion fails.
   Show it in the RESULT notes (a temporary local edit, not committed).
2. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
   five times in a row in-session; report the measured batched and serial wall times.

Red-test exempt: the defect is load-dependent and cannot be made to fail deterministically on
HEAD; AC 1 is the falsifiable check that the proof was not weakened.

**Do not touch.** Any file under `specfuse/`; any other test class's assertions.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If the serial and batched runs cannot be compared because the
fixture's overhead differs between them by more than a session's length, block and report both
timings rather than choosing a new threshold.
