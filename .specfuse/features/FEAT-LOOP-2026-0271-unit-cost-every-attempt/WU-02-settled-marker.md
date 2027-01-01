---
id: FEAT-LOOP-2026-0271/T02
type: implementation
status: done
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
attempts: 1
duration_seconds: 383.672
cost_usd: 1.246995
input_tokens: 42
output_tokens: 33388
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
gate_set: code
driver_version: 0.38.0
started_at: 2027-01-01T16:41:56.834920+00:00
cost_settled_through: 2027-01-01T16:48:20.611788+00:00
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

## Notes

`write_cost_to_wu` calls reached from `run()` (line numbers in `specfuse/loop/loop.py` after this unit):

| Line | Path | Status after | Committed | Ends the cycle |
|---|---|---|---|---|
| 4618 | judge cost fold (`record_judge_cost_fold`) | `done` | yes | yes |
| 16172 | `replan_unchanged_body` | `blocked_human` | yes | yes |
| 17445 | `deterministic_refusal_repeat` | `blocked_human` | yes | yes |
| 17587 | `prep_halted` (now after its outcome) | `blocked_human` | yes | yes |
| 17647 | agent `blocked` (now after its outcome) | `blocked_human`, or re-armed by a fix unit | yes | yes |
| 17883 | `passed` | `done` | by the squash | yes |
| 17979 | `undeclared_driver_edit` | `pending` | yes | **no** |
| 18256 | unplanned contract change (close) | `blocked_human` | yes | yes |
| 18572 | `could_not_run` | `blocked_human` | yes | yes |
| 18666 | `spinning_signature_repeat` | `blocked_human` | yes | yes |
| 18772 | `preexisting_gate_failure` | `pending` | yes | **no** |
| 18826 | `convergence_plateau` | `blocked_human` | yes | yes |
| 18932 | attempts exhausted | `blocked_human` | yes | yes |

The two paths that do not end the cycle are safe: each builds its
`attempt_outcome` before the write, so the marker covers it, and the next
dispatch carries the committed `cost_usd` forward.

Choices this unit made beyond the body:

- The committed per-cycle fields seed `cum_usage` only when
  `cost_settled_through` exists. Without a marker the events alone are read;
  adding both would count a unit settled by an older driver twice.
- On a re-arm dispatch, `task_started` and `re_arm_dispatched` are flushed
  before the seed reads `events.jsonl`. Buffered, the floor was invisible to
  this dispatch and was lost if the process died before its first outcome.

Known limits:

- The unplanned-contract-change halt (close units only) records the attempt's
  cost in frontmatter but emits no `attempt_outcome` for it. Unchanged here.
- Dead attempts followed by a block that writes no cost (pre-dispatch refusals)
  and then a re-arm fall behind the `re_arm_dispatched` floor.
