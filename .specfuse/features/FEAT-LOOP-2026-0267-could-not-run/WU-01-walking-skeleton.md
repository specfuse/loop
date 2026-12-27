---
id: FEAT-LOOP-2026-0267/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 7.00
effort: high
produces:
  - specfuse/loop/loop.py
  - tests/test_could_not_run.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T20:57:26.859021+00:00
duration_seconds: 177.472
cost_usd: 0.709895
input_tokens: 62
output_tokens: 14806
---

# T01 — walking skeleton: a `listen EPERM` gate failure is `could_not_run`, uncharged, and halts

**Objective.** Wire the thinnest path end to end: a verification gate that fails with `listen EPERM`
in its output ends the attempt as `could_not_run` / `sandbox`, the attempt is given back, the unit
becomes `blocked_human`, and the run halts with return code 1 and a `human_escalation` reason
`could_not_run`. This makes the gate's oracle, `tests/test_could_not_run.py`, exist and pass. Tracer
bullet: the full marker catalogue and project markers (T02), the broad run (T03) and the docs and
lint (T04) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0267/T01`; `GATE-01.md` clauses 1–3; PLAN.md decisions 1, 2 and 4. In
`specfuse/loop/loop.py`: the class is decided in `parse_gate_failure_signature`; the attempt loop is
`for attempt in range(1, wu_max_attempts+1)` with its failed path after `verify`; the uncharged
precedent is `undeclared_driver_edit` (`set_wu attempts attempt-1`); `emit_attempt_outcome` emits the
outcome (call sites pass the outcome as a literal, which `tests/test_attempt_outcome_contract.py`
reads from the source); escalation reasons must be listed in `REPLAN_OPTION_SCOPE`. The "re-run
outside the sandbox" wording precedent is `require_session_env_writable`. The marker catalogue's
shape: `DEGRADED_ORACLE_MARKERS` / `detect_degraded_oracle`. Test harness:
`tests/test_cost_tracking.py` (`integration_workspace`, `write_minimal_feature`, patching
`loop.dispatch` and `loop.verify`), where `verify` returns `(False, "<gate output>")`.

**Acceptance criteria.**

1. Red first: `tests/test_could_not_run.py` (new) fails on HEAD. Classes include `OutcomeTest`,
   `NotChargedTest` and `BriefTest`.
2. `OutcomeTest`: a `tests` gate failing with `listen EPERM: operation not permitted 127.0.0.1` gives
   one `attempt_outcome` with `outcome: could_not_run` and `failure_class: sandbox`; the same gate
   failing with an ordinary assertion error gives `failed` / `tests` as before.
3. `NotChargedTest`: after the `could_not_run` attempt, the unit's `attempts` equals its value before
   the attempt, its status is `blocked_human`, the dispatcher was called once, and `loop.run()`
   returned 1 with a `human_escalation` reason `could_not_run`.
4. `BriefTest`: the printed halt names the gate and the marker ("could not run: tests, …"), quotes
   the matching line, and gives a re-run command.
5. `python3 -m unittest tests.test_could_not_run -b` passes, and so do
   `tests.test_attempt_outcome_contract` (add `could_not_run` to the doc table in
   `docs/methodology.md` only if this test requires it now), `tests.test_cost_tracking` and
   `tests.test_human_work_unit`.

**Do not touch.** The broad run (T03); `verification.yml` keys (T02).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If the attempt-outcome contract test cannot pass without the docs table,
add the one row and say so; do not weaken the test.
