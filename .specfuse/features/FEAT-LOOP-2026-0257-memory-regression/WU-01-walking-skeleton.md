---
id: FEAT-LOOP-2026-0257/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.50
effort: high
produces:
  - specfuse/loop/lint_monitoring.py
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_memory_regression.py
  - tests/test_app_insights_query_schema_check.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T16:27:43.939794+00:00
duration_seconds: 154.527
cost_usd: 0.83349
input_tokens: 42
output_tokens: 22864
---

# T01 — walking skeleton: a memory regression from one query

**Objective.** Wire the thinnest path end to end: a `memory-regression` check dispatches to a
`MemoryRegressionAdapter` whose one query joins the component's role instances and versions to
Container Insights pods and their working-set samples at `at_age`, and the adapter files one
finding when the new version's median clearly exceeds the previous one's. This makes the gate's
oracle, `tests/test_memory_regression.py`, exist and pass. Tracer bullet: the full comparison rules
(T02) and the lint and docs (T03) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0257/T01`; `GATE-01.md` clauses 1, 4 (the plain case) and 5 (artifact
shape); PLAN.md decisions 1, 2, 4, 5 and 6; issue #3729. Patterns in
`specfuse/monitor/providers/azure_app_insights.py`: `HttpStatusRegressionAdapter` (constructor
keywords `deploy_signal`, `window_after_deploy`, `reference_time`, `since`; one finding per pattern;
`FailureArtifact` with no version in the signature; `redact_artifact`), `_version_scope` and
`_REGRESSION_LOOKBACK`, and `_resource_pressure_query` (how `Perf.InstanceName` ends
`/<PodUid>/<ContainerName>`). Tests: `tests/test_resource_pressure.py` (stub transport, the CLI
dispatch test). Registration: add `memory-regression` to `CHECK_TYPES` in
`specfuse/loop/lint_monitoring.py` and to `_TARGETLESS_CHECK_TYPES` there; the CLI finds the adapter
by class name (`_find_adapter_class`) and builds it through `_build_adapter`, whose keyword set
filters by the adapter's signature; add `at_age`, `ratio`, `min_delta` and `container` there
(`specfuse/monitor/cli.py`) if the adapter takes them. Columns: `AppRoleName`, `AppRoleInstance`,
`AppVersion`, `TimeGenerated` in the App tables; `KubePodInventory.Name`, `PodUid`,
`PodCreationTimeStamp`; `Perf` as in `_resource_pressure_query`. Use Microsoft's documented schemas;
add every table and column to the workspace reference that
`tests/test_app_insights_query_schema_check.py` checks against, any new KQL keyword to its
`_KQL_KEYWORDS`, and the query to its `_BUILT_IN_QUERIES`. The query returns one row per (version,
first sighting, pod, container) with that container's median in the at-age slice; the adapter does
the rest.

**Acceptance criteria.**

1. Red first: `tests/test_memory_regression.py` (new) fails on HEAD. Classes include
   `DispatchTest`, `RegressionFiresTest` and `ArtifactShapeTest`.
2. `DispatchTest`: the monitor CLI resolves `memory-regression` to `MemoryRegressionAdapter` for the
   Azure provider, and a check run makes exactly one `run_query` call whose text names the
   configured component and contains no value taken from a returned row.
3. `RegressionFiresTest`: a previous version whose pods measure 300 MiB at `at_age` and a new
   version, evaluable at the reference time, whose pods measure 500 MiB, file one finding; the same
   with the new version at 310 MiB files nothing.
4. `ArtifactShapeTest`: `check_type` and `failure_class` are `memory-regression`; the signature
   carries no version (two regressing releases of one component share it; two components differ);
   the context names both versions, each median in MiB, the pod counts and a reproduce query.
5. `python3 -m unittest tests.test_memory_regression -b` passes, and so do, by name:
   `tests.test_app_insights_query_schema_check`, `tests.test_app_insights_workspace_schema`,
   `tests.test_app_insights_adapters`, `tests.test_monitor_cli`, `tests.test_lint_monitoring`,
   `tests.test_resource_pressure`, `tests.test_http_status_regression_adapter`.

**Do not touch.** The equal-age, selection, threshold and skip-line rules (T02); docs and examples
(T03); the other adapters' behaviour.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5, plus
`python3 -c "from specfuse.monitor.providers.azure_app_insights import MemoryRegressionAdapter"`.

**Escalation triggers.** If a test requires every check type to carry documentation or lint rules
this unit does not write, give it the minimum and say so, or block naming the test.
