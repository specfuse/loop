---
id: FEAT-LOOP-2026-0262/T12
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - tests/test_parallel_dispatch_oracle.py
  - tests/test_status_contract.py
runs_tests:
  - tests/test_progress_push_contract.py
  - tests/test_status_plan_contract.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-25T02:23:41.538869+00:00
duration_seconds: 1216.159
cost_usd: 0.517447
input_tokens: 56
output_tokens: 13840
---

# T12 — measure what this feature adds to a batch's bookkeeping; close the doc's reverse direction

**Objective.** Settle two items gate 2 carried forward, neither of which changes what the
driver does: whether `TestObservable.test_clause` is flaky because of this feature (gate 2
Finding 5), and whether every gate 1 key that a run can write is documented (gate 2 open
question 5, unowned for two gates).

**Context.** `FEAT-LOOP-2026-0262/T12`; `RETROSPECTIVE.md` "Gate 2 / Findings for G2-PLAN" 5
and "Open questions from `GATE-02.md`" 5. Runs last, after T09 adds the event hooks, so the
measurement covers everything this feature adds to the batch path.

Both `produces:` paths exist (gates 1 and 2); this unit edits them.

- **Finding 5.** `tests/test_parallel_dispatch_oracle.py` `TestObservable.test_clause` asserts
  a three-member batch's `wall_seconds` is below `sum_session_seconds` (2 s stub sessions) and
  that the sum is within 10% of 6 s. In gate 2's close it failed four of nine runs at load
  average 26–95, and passed in both broad runs. Since gate 2, every unit or gate status write
  also re-gathers the plan (`progress.refresh_outlook` → `loop.progress_outlook_inputs`,
  0.18–0.31 s per call measured on this feature under load), and since T09 each hook also
  enqueues an event. Comparing against the pre-gate-2 driver needs a tree this unit cannot
  check out (no git), so measure the added cost directly instead.
- **Measure.** In a throwaway script under `$TMPDIR` (not committed), run `test_clause`'s
  scenario with `progress.refresh_outlook` and `progress_events.emit` wrapped to sum their own
  wall time, five times, and record: load average (`os.getloadavg()`), each run's
  `wall_seconds`, `sum_session_seconds`, and the time inside the two wrapped functions that
  falls inside the batch window, and whether that time runs on the batch's critical path
  (between the last member's session end and `parallel_batch_finished`, or inside a session's
  measured duration). Put the table in `notes`.
- **Decide, by the rule below, and say which branch applied.**
  - If the wrapped time inside the batch window is **≥ 0.3 s** on average, this feature made the
    test slower: do **not** loosen the test. Report a fenced `result` block
    (`status: blocked`) with the table, naming where the time goes, so a fix to the refresh
    (for example, not re-reading the arm predicate on a unit status write) is planned with a
    reviewer's eyes on `loop.py`, a judge module.
  - If it is **< 0.3 s**, the flake is the machine's load, not this feature: replace the two
    wall-clock assertions' fixed bounds with bounds that scale with measured overhead (assert
    `sum_session_seconds` within 10% of the **sessions' own measured durations**, and
    `wall_seconds` below the sum **plus the measured bookkeeping**, never below
    `_SESSION_SECONDS`), keeping what each assertion proves (that the sessions ran at once,
    and that the batch wall clock covers them). The test's docstring names this unit and the
    measurement.
- **Open question 5.** `tests/test_status_contract.py` `TestDocumentedKeys` asserts its
  collecting run's keys are documented, and the reverse direction only for `plan`, `halt_at`,
  `eta`. Add: `batch_sessions` and `stop_reason` are in `documented_keys()`; every key of every
  STATUS.json sample `TestObservable` reads (which carry `batch_sessions`) is documented
  (reuse `undocumented`); and a status file read after a run's stop has a non-null
  `stop_reason` whose value is one the doc lists.

**Acceptance criteria.**

1. `notes` carries the measurement table (five runs, load average, the four numbers) and names
   the branch the rule chose. A `blocked` result under the ≥ 0.3 s branch is a correct outcome
   for this unit, not a failure.
2. Under the < 0.3 s branch: `TestObservable` passes ten consecutive runs on this machine,
   recorded in `notes` with the load average, and each assertion's intent is kept (a positive
   control: with the batch forced serial, the concurrency assertion fails).
3. `TestDocumentedKeys` asserts `batch_sessions` and `stop_reason` as above, and passes; with a
   key removed from a fixture copy of the doc, the new assertion fails (positive control).

**Do not touch.** Any file under `specfuse/` (this unit measures and edits tests only).
`tests/test_halt_decisions_pinned.py`. `docs/status-file.md` (if a key is undocumented, see the
escalation trigger).

**Verification.** The narrow tier for `implementation`, plus this command, which passes:
`python3 -m unittest tests.test_parallel_dispatch_oracle tests.test_status_contract tests.test_progress_push_contract tests.test_status_plan_contract -b`.

**Escalation triggers.** The ≥ 0.3 s branch above: a fenced `result` block
(`status: blocked`) with the table. If a gate 1 key a run writes is missing from
`docs/status-file.md`, block the same way naming the key; the doc fix belongs to a unit
allowed to edit `docs/`.
