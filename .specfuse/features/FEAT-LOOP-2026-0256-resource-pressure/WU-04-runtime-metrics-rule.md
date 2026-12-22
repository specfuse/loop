---
id: FEAT-LOOP-2026-0256/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - .specfuse/rules/design-for-diagnosis.md
  - specfuse/loop/data/rules/design-for-diagnosis.md
  - tests/test_runtime_metrics_rule.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T16:10:36.383266+00:00
duration_seconds: 20.601
cost_usd: 0.119588
input_tokens: 8
output_tokens: 2162
---

# T04 — design-for-diagnosis: a container workload exports its runtime's memory metrics

**Objective.** The rule a component follows so that a `resource-pressure` finding can be diagnosed:
it says what grew, not only that the pod grew.

**Context.** `FEAT-LOOP-2026-0256/T04`; `GATE-01.md` clause 5 (rule); PLAN.md decision 7.
`.specfuse/rules/design-for-diagnosis.md` is canonical; `scripts/sync-scaffold.sh` copies it to
`specfuse/loop/data/rules/`. Add a section in the file's existing shape (heading, the rule, why,
what to emit, an example) after "Data-store work queues report a backlog snapshot": a container
workload exports its runtime's memory metrics to the same telemetry the monitor reads (managed
heap and GC counts — for example .NET's `System.Runtime` meter, the JVM's memory pool MXBeans,
Node's `process.memoryUsage()`), and names `resource-pressure` as the check whose findings need
them. This file is a judge-path surface; the terminal judge-editing stop will halt before the
close for the operator's acknowledgement, which is expected.

**Acceptance criteria.**

1. Red first: `tests/test_runtime_metrics_rule.py` (new) fails on HEAD; it asserts the section
   heading exists in both copies, names `resource-pressure`, and names at least the .NET, JVM and
   Node examples.
2. Both copies are identical (`tests.test_scaffold_data_in_sync` passes).
3. `python3 -m unittest tests.test_runtime_metrics_rule tests.test_scaffold_data_in_sync -b` passes,
   and so does `tests.test_heartbeat_emission_contract`.

**Do not touch.** Any other rule file; code.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** None expected beyond the judge-editing stop.
