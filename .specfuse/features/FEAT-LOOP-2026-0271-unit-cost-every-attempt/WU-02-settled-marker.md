---
id: FEAT-LOOP-2026-0271/T02
type: implementation
status: pending
planned_cost_usd: 3.00
model: sonnet
effort: high
produces:
  - specfuse/loop/cost.py
  - specfuse/loop/loop.py
  - tests/test_unit_cost_oracle.py
  - tests/test_unit_cost_settled.py
runs_tests:
  - tests/test_cost_tracking.py
  - tests/test_lifetime_accounting.py
  - tests/test_rearm_fold_survives_block.py
  - tests/test_rearm_fold_marker.py
  - tests/test_cost_lifetime.py
attempts: 0
duration_seconds: 0.0
cost_usd: 0.0
input_tokens: 0
output_tokens: 0
re_arm_count: 1
re_arm_history:
  -
    timestamp: 2027-01-01T16:41:48+00:00
    prior_status: blocked_human
    prior_attempts: 1
    prior_cost_usd: 0.49449
    prior_duration_seconds: 93.342
    reason: Run again with the updated plan
cumulative_cost_usd: 0.49449
cumulative_duration_seconds: 93.342
cumulative_input_tokens: 26
cumulative_output_tokens: 10868
cumulative_attempts: 1
folded_through_re_arm: 1
---

# T02 — nothing is counted twice, however the unit's cycles ended

**Objective.** A unit's `cumulative_cost_usd` at `task_completed` equals the sum of its
`attempt_outcome` costs in `events.jsonl` across dead processes, blocks, re-arms and restarts, and
a unit settled by a driver from before this feature is not recovered twice.

**Context.** `FEAT-LOOP-2026-0271/T02`; `GATE-01.md` clause 2; PLAN.md decisions 1 and 9;
[FEAT-LOOP-2026-0067/G1-CLOSE/state-not-value] (marker stamped with the effect, idempotence proved by
calling twice) and [FEAT-LOOP-2026-0056/G1-CLOSE-INTERMEDIATE/survival-needs-the-whole-path-set]
(list what destroys the state before writing the tests). Read what T01 shipped first. Three changes:
(a) replace T01's marker-absent rule with decision 1's: the attempts after the later of the unit's
latest `task_completed` and latest `re_arm_dispatched` event, or all of them when it has neither;
(b) `write_cost_to_wu` stamps `cost_settled_through` before its early return too; (c) list every
`write_cost_to_wu` call in `run()` in the unit's notes and confirm each one ends the cycle
(`blocked_human` or `done`) and is committed. The destroyers to test against are the per-attempt
`reset --hard head_before`, `fold_cumulative_on_rearm`, the operator re-arm (`specfuse.loop.rearm`)
and a restart with no attempt in between. Un-skip `RecoveryIsIdempotentTest` in the oracle.

**Resolution of this unit's first escalation (PLAN.md decision 1, amendment).** Attempt 1 blocked on
two defects in decision 1; both are now design, not patches. (d) Seed `cum_usage` at dispatch start
from the unit's committed per-cycle fields plus the unsettled attempts, so the `undeclared_driver_edit`
refusal's committed write (~`loop.py:17970`) is carried by the retry, not overwritten. (e) An attempt
is unsettled only when it is after the latest of `cost_settled_through`, the unit's latest
`task_completed` and its latest `re_arm_dispatched`; this replaces (a) and covers the marker-absent
case. (f) Where the `prep_halted` and agent-`blocked` paths can build their `attempt_outcome` before
`write_cost_to_wu`, reorder them; the `passed` path stays as it is (the squash commits frontmatter
first) and relies on the `task_completed` floor. Record the call-site list from attempt 1 in the notes.

**Acceptance criteria.**

1. Red first: `tests/test_unit_cost_settled.py::MarkerAbsentRuleTest::test_rearmed_unit_recovers_only_after_re_arm_dispatched`
   (new) fails on HEAD. The fixture has a unit with `re_arm_count: 1`, no marker, a `re_arm_dispatched`
   event, then one dead attempt.
2. `MarkerAbsentRuleTest`: attempts before the latest `task_completed` or `re_arm_dispatched` are not
   recovered, and those after are. A zero-cost outcome still stamps `cost_settled_through`.
3. `RecoveryIsIdempotentTest` (in `tests/test_unit_cost_oracle.py`, un-skipped; clause 2): in
   every case the clause lists, `cumulative_cost_usd` equals the summed `attempt_outcome` costs to
   within 1e-6, and two restarts with no attempt between them recover the same set.
4. `InFlightWriteCarriedTest` (new, in `tests/test_unit_cost_settled.py`): a committed cost and
   marker from an in-flight refusal, then a retry that passes, gives `cost_usd` equal to both
   attempts' sum. `LateOutcomeNotRecountedTest` (new): a `passed` or blocked write stamped before its
   `attempt_outcome`, then a re-arm and a dead attempt, recovers only the dead attempt.
5. The test in criterion 1 passes, `RecoveryIsIdempotentTest` passes, and so do the `runs_tests:`
   modules.

**Do not touch.** `fold_cumulative_on_rearm`, `detect_rearm_dispatch` and `specfuse/loop/rearm.py`
(read, not edited); `parse_claude_json_output` and `emit_attempt_outcome` (T03); `prepare_unit_dispatch`
(T04).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a path ends a cycle and the unit can be dispatched again with neither a
`task_completed` nor a `re_arm_dispatched` event after its `attempt_outcome`, block and name it: the
floor rule does not cover it. If a case's sum cannot match without
changing `fold_cumulative_on_rearm`, block with the case.
