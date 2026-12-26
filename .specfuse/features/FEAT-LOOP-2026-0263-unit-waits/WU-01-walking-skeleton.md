---
id: FEAT-LOOP-2026-0263/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 7.00
effort: high
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/stop_rules.py
  - specfuse/loop/lint_plan.py
  - tests/test_unit_waits.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T18:52:47.525790+00:00
duration_seconds: 232.178
cost_usd: 0.764858
input_tokens: 46
output_tokens: 21584
---

# T01 — walking skeleton: a unit waits until `not_before`, the run exits 4, a later run resumes it

**Objective.** Wire the thinnest path end to end: a unit with `waits.not_before` in the future is
parked `waiting`, the run exits with return code 4 when nothing else can run, and a later run whose
clock is past `not_before` sets it `pending` and dispatches it. This makes the gate's oracle,
`tests/test_unit_waits.py`, exist and pass. Tracer bullet: checks (T02), sleeping and giving up
(T03), the other deciders (T04), reporting (T05) and the full lint (T06) may be absent; stubs are
permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0263/T01`; `GATE-01.md` clauses 1 and 3 (the exit half); PLAN.md
decisions 1, 3, 4 and 5. The run loop is `loop.run()` (`specfuse/loop/loop.py`, around the `while
True: pending = ready(units, done_ids)` loop); runnable units come from `stop_rules.ready_units` with
`DISPATCHABLE`, and the stop table is in `stop_rules.py` (add `STOP_WAITING`, return code 4, and an
`EXIT_WAITING = 4` beside `EXIT_DRIVER_RESTART_REQUIRED` in `loop.py`). Unit front matter is read by
`load_wu` (`waits:` is a block mapping; `_miniyaml` refuses inline mappings) and written with
`Backend.set_wu` / `write_frontmatter_field` (single-line scalars: write `waiting_since` that way).
Make the clock injectable (a module-level `_now()` the tests patch) rather than reading
`datetime.now` inline. `lint_plan.VALID_STATUS` must accept `waiting` so the fixture lints. Test
harness pattern: `tests/test_human_work_unit.py` (`TestHumanWorkUnitHalt`: a temp git repo, a stubbed
dispatcher, `loop.run(None, dry_run=False)`).

**Acceptance criteria.**

1. Red first: `tests/test_unit_waits.py` (new) fails on HEAD. Classes include `ParkOnTimeTest` and
   `ResumeOnTimeTest`.
2. `ParkOnTimeTest`: in a fixture feature where T01 is done and T02 has `waits.not_before` an hour
   after the injected clock, `loop.run()` returns 4, T02's front matter has `status: waiting` and a
   `waiting_since`, the stub dispatcher was never called for T02 or for T03 that depends on it, and an
   independent T04 ready in the same gate was dispatched in that run.
3. `ResumeOnTimeTest`: the same fixture with the clock two hours later: T02 goes `waiting` →
   `pending` and is dispatched in that run; `waiting_since` stays as written.
4. A feature with no `waits:` anywhere runs exactly as before (the existing human-unit and
   stop-rules test modules pass unchanged).
5. `python3 -m unittest tests.test_unit_waits -b` passes, and so do `tests.test_human_work_unit`,
   `tests.test_stop_rules` and `tests.test_run_progress`.

**Do not touch.** STATUS.json and events (T05), `gate_eval`, `arm_eval`, `lint_closing` (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If `progress._halt_view` or another table keyed by stop kind raises on the
new kind before T05, add the minimal entry and say so; do not suppress the error.
