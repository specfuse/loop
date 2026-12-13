---
id: FEAT-LOOP-2026-0258/T01
type: implementation
status: done
attempts: 2
planned_cost_usd: 4.00
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_heartbeat_outcome.py
  - tests/test_app_insights_query_schema_check.py
model: sonnet
effort: high
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T14:13:36.222831+00:00
duration_seconds: 118.766
cost_usd: 0.777433
input_tokens: 26
output_tokens: 16479
---

# T01 — walking skeleton: `failing-schedule` from the heartbeat's outcome values

**Objective.** Wire the thinnest path end to end: the heartbeat query returns each schedule's
latest outcome values, and the `heartbeat` adapter files `failing-schedule` from
`consecutiveFailures`. This makes the gate's oracle, `tests/test_heartbeat_outcome.py`, exist
and pass. This is the tracer bullet: the other two findings (T02), per-target `ingestion_lag`
and the lint (T03) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0258/T01`; `GATE-01.md` clauses 1, 2 and 5; PLAN.md decisions 5–6;
issue #3754. Surfaces: `_heartbeat_query`, `HeartbeatAdapter.fetch_failures`,
`_build_artifact`, `_heartbeat_context` in `specfuse/monitor/providers/azure_app_insights.py`.
Follow the existing tests' stub-transport pattern (`tests/test_heartbeat_adapter.py`,
`StubTransport`). The query must stay one query: replace the `AppEvents` `summarize` with
`arg_max(TimeGenerated, Properties)` per schedule name, keep `first_heartbeat =
min(TimeGenerated)` for the grace rule (#3504) and `last_heartbeat`, and project the four
values as columns; the `AppRequests` join (`last_run`, `last_result`) and `host_last_seen` are
unchanged. Name the four property names as module constants beside
`HEARTBEAT_SCHEDULE_PROPERTY`, as the emission contract test expects of the existing two. The
values arrive as strings.

**Acceptance criteria.**

1. Red first: `tests/test_heartbeat_outcome.py` (new) is written before the adapter change, and
   `python3 -m unittest tests.test_heartbeat_outcome -b` fails on HEAD (module or behaviour
   missing). Its classes include `NoOutcomeValuesTest` and `FailingScheduleTest`.
2. `NoOutcomeValuesTest`: rows with none of the four values give exactly today's findings for
   a silent and a healthy target (same failure classes, signatures and count).
3. `FailingScheduleTest`: `consecutiveFailures: "2"` on a target with no
   `max_consecutive_failures` files one finding with `failure_class` `failing-schedule` and
   signature `heartbeat:{name}`; `max_consecutive_failures: 3` files nothing; `0` files nothing;
   `""`, a missing key and `"abc"` each file nothing.
4. A failing and a silent target on the same component yield findings with different
   `fingerprint_artifact` values.
5. The query test asserts one query, `arg_max(TimeGenerated, Properties)`, `first_heartbeat`
   kept, and the four values projected; `tests/test_app_insights_query_schema_check.py`'s
   workspace reference covers any new column or keyword so `TestBuiltInQueriesMatchWorkspaceSchema`
   passes.
6. `python3 -m unittest tests.test_heartbeat_outcome -b` passes, and so do the existing
   modules this change can break: `tests.test_heartbeat_adapter`, `tests.test_heartbeat`,
   `tests.test_heartbeat_early_firing`, `tests.test_heartbeat_ingestion_lag`,
   `tests.test_heartbeat_emission_contract`, `tests.test_app_insights_adapters`,
   `tests.test_app_insights_query_schema_check`, `tests.test_app_insights_workspace_schema`,
   and `tests.test_monitor_cli` (`TestAllCheckTypesDispatch`). Run them by name: the narrow
   tier selects only `produces:` modules (LEARNINGS `[FEAT-LOOP-2026-0204/G1-CLOSE]`).

**Do not touch.** `lint_monitoring.py`, the rules and docs (T03, T04), `stuck-tick` and
`no-recent-success` (T02), `HEARTBEAT_INGESTION_LAG` handling (T03).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 6.

**Escalation triggers.** If the existing heartbeat tests cannot stay green with
`arg_max(TimeGenerated, Properties)` (a fixture depends on the old `summarize` shape in a way
that changes what a silent target means), block and name the test: that is a behaviour
question, not a fixture edit.
