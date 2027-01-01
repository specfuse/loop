---
id: FEAT-LOOP-2026-0271/T01
type: implementation
status: done
planned_cost_usd: 3.00
model: sonnet
effort: high
produces:
  - specfuse/loop/cost.py
  - specfuse/loop/loop.py
  - tests/test_unit_cost_oracle.py
produces_driver_helper:
  - seed_recovered_usage
runs_tests:
  - tests/test_cost_tracking.py
  - tests/test_lifetime_accounting.py
  - tests/test_rearm_fold_survives_block.py
  - tests/test_caller_check_ratchet.py
gate_set: code
driver_version: 0.38.0
started_at: 2027-01-01T15:27:18.017063+00:00
attempts: 1
duration_seconds: 238.111
cost_usd: 0.553085
input_tokens: 32
output_tokens: 13605
---

# T01 — walking skeleton: a dead process's attempt reaches `task_completed`

**Objective.** Tracer bullet for the gate. Wire the thinnest path so the oracle,
`tests/test_unit_cost_oracle.py`, exists and passes: an attempt flushed by a driver process that
died before the unit settled is counted in the next process's `task_completed` and frontmatter
`cost_usd`. The marker-absent fallback for re-armed units and the idempotence cases (T02), the
partial marker (T03) and the close section (T04) may be absent. Stubs are permitted in this unit
only.

**Context.** `FEAT-LOOP-2026-0271/T01`; `GATE-01.md` clause 1; PLAN.md decisions 1, 2, 5, 11.
In `cost.py`, add `unsettled_attempts(events_path, wu_id, settled_through)`. It returns the unit's
`attempt_outcome` payloads, each with its timestamp, whose timestamp is later than `settled_through`
(an ISO string, or `None` for "none settled"). Compare parsed datetimes, not strings, and never
raise, like `_events_cost_sum`. In `loop.py`, `write_cost_to_wu` stamps `cost_settled_through`
(current UTC ISO time) whenever it writes cost (T02 extends this to its early return). At dispatch
start, after the re-arm fold (`_is_rearm = detect_rearm_dispatch(wu)`) and before the attempt loop,
seed `cum_usage` from the unsettled attempts through a new `seed_recovered_usage(wu,
events_path)`, which returns the seeded usage and the recovered attempts. For now: with the marker
present, the attempts after it; with it absent and `re_arm_count` 0, all of the unit's attempts;
with it absent and `re_arm_count` above 0, none (T02 replaces this with decision 1's marker-absent
rule). `task_completed` gains `last_attempt_cost_usd`, `recovered_cost_usd` and
`recovered_attempts`. Print one line when anything was recovered. Harness:
`tests/test_cost_tracking.py`'s `TestCostTrackingIntegration` (`_patch`, `with_deliverable`,
`_write_verification_yml`).

The oracle imports only `tests._loop_loader`, `tests._workspace`, `tests.test_driver_integration`
and the standard library at module level. It holds three further classes skipped with
`unittest.skip("FEAT-LOOP-2026-0271/T0N fills this")`: `RecoveryIsIdempotentTest` (T02),
`PartialUsageMarkedTest` (T03) and `CloseToldRecordedCostTest` (T04).

**Acceptance criteria.**

1. Red first: `tests/test_unit_cost_oracle.py::DeadProcessCostRecoveredTest::test_dead_attempt_counts_in_task_completed`
   (new) fails on HEAD.
2. `DeadProcessCostRecoveredTest` (clause 1): the fixture has a dead $0.72 attempt and then a $1.03
   pass. `task_completed` has `cost_usd` 1.75, `cumulative_cost_usd` 1.75, `last_attempt_cost_usd`
   1.03, `recovered_cost_usd` 0.72 and one `recovered_attempts` entry. The frontmatter has `cost_usd`
   1.75 and `cost_settled_through`. A unit with no dead attempt has `recovered_cost_usd` 0.0 and an
   empty list.
3. `tests/test_cost_tracking.py::TestCostTrackingIntegration::test_cost_sums_every_attempt_when_the_unit_passes`
   passes unchanged.
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `fold_cumulative_on_rearm` and `detect_rearm_dispatch` (read, not edited);
`parse_claude_json_output` and `emit_attempt_outcome` (T03); `prepare_unit_dispatch` (T04); docs
and rules (T05).

**Verification.** The narrow tier for `implementation`;
`python3 -c "from specfuse.loop.cost import unsettled_attempts"`;
`grep -c "^def seed_recovered_usage" specfuse/loop/loop.py` prints 1.

**Escalation triggers.** If an existing cost test fails because a unit now recovers attempts it
should not, the selection is wrong: fix it, never the test, and block if you cannot tell which is
wrong. If `unsettled_attempts` is absent from the files you edited, emit `status: blocked`.
