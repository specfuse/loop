---
id: FEAT-LOOP-2026-0272/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
effort: high
produces_driver_helper:
  - maybe_auto_close_plan_next
produces:
  - specfuse/loop/loop.py
  - tests/test_close_profile_plan_next.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:39:45.145114+00:00
duration_seconds: 142.672
cost_usd: 0.63609
input_tokens: 44
output_tokens: 15917
---

# T05 — an adopted feature's `plan-next` auto-closes on plan when the next gate is already drafted

**Objective.** For an adopted multi-gate feature closing a gate under `light`, a `plan-next` that
has nothing to plan, because the next gate is already drafted and the gate stayed on plan, is
auto-closed by the driver instead of dispatched; every other `plan-next` runs as today.

**Context.** `FEAT-LOOP-2026-0272/T05`; `GATE-01.md` clause 6; PLAN.md decisions 7, 19.
`maybe_auto_close_intermediate` (loop.py) is the shape to copy: `_already_auto_closed` and
`_close_wu_disables_auto_close` short-circuits, `evaluate_auto_close(feature_dir, gate.number)`,
`_gate_impl_deliverables_present`, then the on-disk writes and one `auto_close_decision` event. Add
`maybe_auto_close_plan_next` with two extra conditions: the feature is adopted
(`_initiative_without_roadmap_row`) and `effective_close_profile(feature_dir, gate.number)` is
`light`; and the next gate in the graph lists at least one unit whose type is not `close`. It writes
`gate_review_filename(N+1)` (never over a drafted review; the `_precreate_gate_review_stub` text
plus the predicate line), sets the unit `done`, `auto_close: true`, `auto_close_reasons: []`, and
emits `auto_close_decision` with `gate_type: plan-next`. Call it in `loop.run` where the
close-intermediate branch sits, for `wu.type == "plan-next"`, honouring `_override_active` the same
way. Test patterns: `tests/test_gate_eval_intermediate_wiring.py` (its harness drives a
close-intermediate then a `plan-next`).

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_plan_next.py::AdoptedPlanNextTest::test_on_plan_drafted_next_gate_auto_closes`
   (new) fails on HEAD.
2. `AdoptedPlanNextTest`: the on-plan adopted case writes the review stub, marks the unit `done`
   with `auto_close: true`, emits one `auto_close_decision` with `gate_type: plan-next`, and never
   dispatches it; a second call emits nothing. Each of these dispatches it and emits no
   `auto_close_decision` for it: a `replan` event in the gate, a next gate listing only its close,
   no `initiative:`, `close_profile: full` with `initiative:`, the unit's `auto_close_disabled: true`,
   and `--force-full-close`.
3. The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
   `tests.test_close_profile_readers`, `tests.test_gate_eval_intermediate_wiring`,
   `tests.test_gate_eval_terminal_wiring`, `tests.test_gate_eval`, `tests.test_autoclose_gate_note`.

**Do not touch.** `gate_eval.py` (the predicate is reused as is); `maybe_auto_close_intermediate` and
`maybe_auto_close_terminal`; the gate-boundary arming; `stop_rules.py`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** If the `plan-next` dispatch branch cannot be reached for a test without a
real session, block naming the seam the harness lacks. If auto-closing `plan-next` leaves the next
gate unarmable by `/arm-gate` or the arm predicate, block: that is a different unit.
