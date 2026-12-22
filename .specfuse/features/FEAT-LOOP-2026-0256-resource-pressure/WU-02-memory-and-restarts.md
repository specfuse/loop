---
id: FEAT-LOOP-2026-0256/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
effort: high
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_resource_pressure.py
  - tests/test_app_insights_query_schema_check.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T16:05:41.018533+00:00
duration_seconds: 195.449
cost_usd: 0.701414
input_tokens: 30
output_tokens: 30785
---

# T02 — `memory-near-limit` and `restart-loop`

**Objective.** The `resource-pressure` adapter files the two other classes from the same single
query: sustained working set near the limit, and restart loops.

**Context.** `FEAT-LOOP-2026-0256/T02`; `GATE-01.md` clauses 3, 4 and 5 (thresholds, context);
PLAN.md decision 3. In `specfuse/monitor/providers/azure_app_insights.py`, extend T01's query: join `Perf` (`ObjectName == "K8SContainer"`, `CounterName in
("memoryWorkingSetBytes", "memoryLimitBytes")`, `InstanceName` ends with `/<PodUid>/<ContainerName>`)
to `KubePodInventory` on pod UID and container for the targets, over `max(window, sustain)`. Keep it
one query (clause 1). `memory-near-limit` needs every sample in the last `sustain` at or above
`memory_ratio` × limit; restarts are the increase of `ContainerRestartCount` within `window`.
Defaults: `sustain` 30m, `memory_ratio` 0.85, `max_restarts` 3; each may be set on the check and
on a target (target wins), parsed with `parse_duration_seconds` for durations.

**Acceptance criteria.**

1. Red first: new classes `MemoryNearLimitTest`, `RestartLoopTest` and `ThresholdOverrideTest` in
   `tests/test_resource_pressure.py` fail on HEAD.
2. `MemoryNearLimitTest`: samples at 0.90 × limit for the whole 30 minutes file one
   `memory-near-limit` whose context gives peak and limit in MiB; one sample at 0.80 inside the span
   files nothing; no limit samples, or no samples in the span, file nothing.
3. `RestartLoopTest`: restart count rising 2 → 5 within `window` files one `restart-loop` with the
   count; 2 → 4 files nothing; `ContainerStatusReason == "CrashLoopBackOff"` files one regardless
   of count.
4. `ThresholdOverrideTest`: a check-level `memory_ratio: 0.95` stops the 0.90 case; a target-level
   `memory_ratio: 0.85` under that check files it again; `max_restarts` and `sustain` likewise one
   case each. The three classes on one workload are three findings with three fingerprints.
5. `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
   `tests.test_app_insights_query_schema_check`, `tests.test_app_insights_workspace_schema`,
   `tests.test_app_insights_adapters`, `tests.test_monitor_cli`.

**Do not touch.** The lint, docs, rules and examples (T03, T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If `Perf`'s `InstanceName` cannot be joined to `KubePodInventory` without a
second query, block and say which column is missing; clause 1's one-query rule is a design point,
not a preference.
