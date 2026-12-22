---
id: FEAT-LOOP-2026-0256/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.50
effort: high
produces:
  - specfuse/loop/lint_monitoring.py
  - specfuse/monitor/artifact.py
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_resource_pressure.py
  - tests/test_app_insights_query_schema_check.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T16:03:56.085576+00:00
duration_seconds: 104.622
cost_usd: 0.533868
input_tokens: 34
output_tokens: 15604
---

# T01 — walking skeleton: `oom-killed` from Container Insights

**Objective.** Wire the thinnest path end to end: a `resource-pressure` check with `{namespace,
name}` targets dispatches to a `ResourcePressureAdapter` whose one query reads Container Insights,
and the adapter files `oom-killed`. This makes the gate's oracle, `tests/test_resource_pressure.py`,
exist and pass. Tracer bullet: `memory-near-limit` and `restart-loop` (T02), the full lint and docs
(T03) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0256/T01`; `GATE-01.md` clauses 1, 2 and 5 (artifact shape); PLAN.md
decisions 1–5; issue #3729. Patterns to follow: `BacklogStalledAdapter` and `_backlog_stalled_query`
in `specfuse/monitor/providers/azure_app_insights.py` (target loop, `FailureArtifact.from_target`,
`_artifact` helper, a reproduce query in the context), `tests/test_backlog_stalled_adapter.py`
(stub transport). Registration: add `resource-pressure` to `CHECK_TYPES` in
`specfuse/loop/lint_monitoring.py`, `("namespace", "name")` to `_TARGET_COORDINATE_FIELDS` in
`specfuse/monitor/artifact.py` and to `_TARGET_REQUIRED_FIELDS` in the lint; the CLI finds the
adapter by class name (`_find_adapter_class`). Query: one KQL over `KubePodInventory` (columns
`TimeGenerated`, `Namespace`, `ControllerName`, `Name` (pod), `ContainerName`,
`ContainerLastStatus` (dynamic: `reason`, `finishedAt`), `ContainerStatusReason`,
`ContainerRestartCount`) for the targets' namespaces over `window`; T02 extends the same query
with `Perf`. Use Microsoft's documented Container Insights schema; add every table and column to
the workspace reference that `tests/test_app_insights_query_schema_check.py` checks against, and
any new KQL keyword to its `_KQL_KEYWORDS`.

**Acceptance criteria.**

1. Red first: `tests/test_resource_pressure.py` (new) fails on HEAD. Classes include
   `DispatchTest`, `OomKilledTest` and `ArtifactShapeTest`.
2. `DispatchTest`: the monitor CLI resolves `resource-pressure` to `ResourcePressureAdapter` for the
   Azure provider, and a check run makes exactly one `run_query` call.
3. `OomKilledTest`: rows with `ContainerLastStatus.reason == "OOMKilled"` and `finishedAt` 10 minutes
   before the reference time file one `oom-killed` for the matching `{namespace, name}`; 2 hours
   before (default `window` 1h) files nothing; reason `Error` files nothing; two pods of one
   workload killed in the window give one finding naming both; a row for another namespace or
   controller files nothing.
4. `ArtifactShapeTest`: the finding's `failure_class` is `oom-killed`, its signature
   `resource-pressure:{namespace}/{name}`, its context names the pods, the last kill's time and a
   reproduce query; two workloads fingerprint apart.
5. `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
   `tests.test_app_insights_query_schema_check`, `tests.test_app_insights_workspace_schema`,
   `tests.test_app_insights_adapters`, `tests.test_monitor_cli`, `tests.test_lint_monitoring`,
   `tests.test_backlog_stalled_adapter`, `tests.test_heartbeat_adapter`.

**Do not touch.** `memory-near-limit`/`restart-loop` (T02); docs, rules and examples (T03, T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5, plus
`python3 -c "from specfuse.monitor.providers.azure_app_insights import ResourcePressureAdapter"`.

**Escalation triggers.** If `TestAllCheckTypesDispatch` (or a similar test) requires every check type
to carry fixtures this unit cannot provide without the other two signals, give it the `oom-killed`
fixture only and say so; if it requires documentation, block and name the test.
