---
id: FEAT-LOOP-2026-0267/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/loop.py
  - tests/test_could_not_run.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T21:02:01.746261+00:00
duration_seconds: 534.276
cost_usd: 0.503422
input_tokens: 48
output_tokens: 10435
---

# T03 — the broad run, and nothing retries or blames the branch

**Objective.** A broad run refused by the environment says so instead of reading as a red gate, and
no retry machinery (spinning detection, re-plan, baseline probe) runs on a `could_not_run`.

**Context.** `FEAT-LOOP-2026-0267/T03`; `GATE-01.md` clauses 2 and 5 (broad run); PLAN.md decisions
4 and 6. In `specfuse/loop/loop.py`: the once-per-gate broad run is `gate_broad_run_check`, whose
failure raises a `human_escalation` with reason `broad_run_gate_failure`; spinning detection is
`detect_spinning_signature_repeat`; the baseline probe is `attribute_failure_to_baseline`
(`baseline_probe_enabled`), whose message (`format_preexisting_gate_failure`) blames the integration
branch; re-plan is `run_replan_turn`.

**Acceptance criteria.**

1. Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `BroadRunTest`,
   `NoRetryMachineryTest`.
2. `BroadRunTest`: a broad run whose failing gate output matches a marker halts with a
   `human_escalation` reason `could_not_run` and the "could not run: <gate>, <marker>" brief; an
   ordinary broad-run failure still halts as `broad_run_gate_failure`.
3. `NoRetryMachineryTest`: with the baseline probe enabled and a unit allowed three attempts, a
   `could_not_run` attempt triggers neither the probe, a re-plan nor a spinning escalation (patched
   functions are not called).
4. `python3 -m unittest tests.test_could_not_run -b` passes, and so do the broad-run and baseline
   test modules (find them by the function names above).

**Do not touch.** Docs and lint (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If the broad run's failing-gate output is not available where the halt is
decided, block and name the function that drops it.
