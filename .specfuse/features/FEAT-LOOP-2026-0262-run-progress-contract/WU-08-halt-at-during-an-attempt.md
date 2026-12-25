---
id: FEAT-LOOP-2026-0262/T08
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/loop/stop_rules.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_stop_rules.py
  - tests/test_progress_push_contract.py
runs_tests:
  - tests/test_halt_decisions_pinned.py
  - tests/test_status_plan_contract.py
  - tests/test_status_contract.py
  - tests/test_scaffold_data_in_sync.py
model: opus
effort: high
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-25T01:25:25.618059+00:00
duration_seconds: 293.615
cost_usd: 1.007601
input_tokens: 34
output_tokens: 10411
---

# T08 — `halt_at` and `eta` stay right while a unit runs

**Objective.** Turn `GATE-03.md` clause 1 green: while an attempt runs, STATUS.json's
`halt_at` says where the run stops if every remaining unit passes (not `blocked`), and `eta`
is not `null` when there is something to estimate. Gate 2's retrospective found the defect
live (Finding 1); gate 3's notifications (T09) report `halt_at`, so this lands first.

**Context.** `FEAT-LOOP-2026-0262/T08`; PLAN decisions 2 and 3; `RETROSPECTIVE.md`
"Gate 2 / Live observation on this run" and "Findings for G2-PLAN" 1; LEARNINGS
`[FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE]` ("a report that predicts the driver's next stop
treats a running unit as one that will pass").

`tests/test_progress_push_contract.py` is new; every other `produces:` path exists (gate 1 or
2) and this unit edits it.

- **The cause.** `Backend.set_wu(wu, "status", "in_progress")` refreshes the outlook at every
  dispatch. `stop_rules.next_stop` walks the gate with `ready_units`, which dispatches only
  `DISPATCHABLE` (`pending`, `ready`) units, so the running unit is never simulated as passing
  and `blocked_stop` finds it neither `done` nor `abandoned`. The value holds for the whole
  attempt.
- **Where the fix goes: `next_stop`, and only there.** `next_stop` is the report's composer:
  `loop.py` never calls it (`grep -n "stop_rules\.next_stop" specfuse/loop/loop.py` prints
  nothing; confirm before editing). Inside `next_stop`, treat a unit whose status is
  `in_progress` as one the walk dispatches and that passes, like a `pending` unit whose
  dependencies are met. Do **not** change `DISPATCHABLE`, `ready_units`, `blocked_stop`,
  `pre_dispatch_stop` or any other function the driver calls: the driver's dispatch loop
  reads them, and an `in_progress` unit at run start is the driver-restart halt, which stays
  out of `halt_at` (the doc already says so).
- **Why not in the gatherer.** Mapping `in_progress` to `pending` in
  `loop.progress_outlook_inputs` would also change `plan`, which copies those same rows and
  must keep showing `in_progress`. Why not in `progress.py`: T06's literal-comparison scan
  forbids status comparisons in the report code.
- **`units_left` counts the running unit.** It is not yet complete, and gate 2's retrospective
  gives the expected value with it counted (`gate_end`, `units_left: 2` for its own close
  plus G2-PLAN). State that in `docs/status-file.md` ("units still to finish before the stop,
  including any running now") and refresh the packaged copy with `scripts/sync-scaffold.sh`
  (LEARNINGS `[FEAT-LOOP-2026-0250/T04]`).
- **The oracle module.** Create `tests/test_progress_push_contract.py`, gate 3's oracle module,
  with four classes: `TestHaltAtDuringAttempt` (this unit, green), and `TestEventCommand`
  (T09), `TestWatchJson` (T10), `TestHerdrWithoutTty` (T11), each a single placeholder test
  under `unittest.skip("owned by FEAT-LOOP-2026-0262/T0n")`. Every module `GATE-03.md`'s
  `feature_oracle` names exists from this unit on (LEARNINGS
  `[FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE]`; gate 2 lost two attempts to a missing one).

**Acceptance criteria.**

1. **Sampled during an attempt.** `TestHaltAtDuringAttempt` drives `loop.run()` on
   `tests/test_status_plan_contract.py`'s `write_three_gate_feature` (`autonomy_default:
   review`), seeded with `seed_completions` (at least four earlier `task_completed` events), with
   a stub agent session that reads `work/STATUS.json` **from inside the session** (while the
   unit is `in_progress`) before it returns a passing result. Every in-session sample has
   `halt_at` `{gate: 2, kind: gate_end, arms_next: false, needs_person: true}`, `units_left`
   equal to the units not yet `done` (running one included), and a non-null `eta` with
   `eta.to` `"gate 2"`; `plan` shows the running unit `in_progress`.
2. **It fails on today's tree.** The result block's `notes` says that AC1's test was run
   against `next_stop` before the edit and failed with `kind: blocked` (quote the assertion
   line). A test that passes before the fix does not prove it.
3. **No driver decision moved.** `tests/test_halt_decisions_pinned.py` passes unedited (its
   SHA-256 is `b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9` before and
   after; put both in `notes`). `tests/test_stop_rules.py` gains: a unit test of `next_stop`
   with one `in_progress` unit (counted and passing), one with an `in_progress` unit that a
   `blocked_human` unit depends on (still `blocked`: the fix does not hide a real block), and
   one asserting `ready_units` and `blocked_stop` still exclude `in_progress` (the driver's
   view is unchanged).
4. **A batch.** A `next_stop` unit test with two units `in_progress` at once (a parallel batch)
   reports `gate_end` with both counted.

**Do not touch.** `tests/test_halt_decisions_pinned.py`. Every `stop_rules` function except
`next_stop` (and a private helper it alone calls). `DISPATCHABLE`. `specfuse/loop/loop.py`
and `specfuse/loop/progress.py` (the fix needs neither; if it does, see the escalation
trigger). Event payloads. The meaning of any STATUS.json key other than the `units_left`
clarification above.

**Verification.** The narrow tier for `implementation`, plus this command, which passes:
`python3 -m unittest tests.test_progress_push_contract tests.test_stop_rules tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract tests.test_scaffold_data_in_sync -b` (the three placeholder classes report as skipped).

**Escalation triggers.** If any pinned test fails after the edit, a driver decision moved:
report a fenced `result` block (`status: blocked`) with the failing pin, and do not edit the
pin or widen the fix. If the fix cannot be made inside `next_stop` without editing a function
the driver calls, or without touching `loop.py`/`progress.py`, block the same way naming the
function and why.
