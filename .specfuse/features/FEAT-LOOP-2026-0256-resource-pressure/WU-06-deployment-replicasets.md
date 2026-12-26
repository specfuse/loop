---
id: FEAT-LOOP-2026-0256/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
effort: high
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_resource_pressure.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T16:10:57.209641+00:00
duration_seconds: 29.013
cost_usd: 0.23898
input_tokens: 16
output_tokens: 6604
---

# T06 — a Deployment target matches its ReplicaSets' pods

**Objective.** A `resource-pressure` target named after a Deployment finds that Deployment's pods.
Container Insights' `KubePodInventory` reports them under their ReplicaSet (`ControllerKind ==
"ReplicaSet"`, `ControllerName == "<deployment>-<pod-template-hash>"`), whose name changes on every
rollout, so T01's exact `ControllerName in (...)` filter matches no Deployment at all.

**Context.** `FEAT-LOOP-2026-0256/T06`; `GATE-01.md` clause 1 (amended); PLAN.md decision 1
(amended). Surfaces in `specfuse/monitor/providers/azure_app_insights.py`: `_resource_pressure_query`
(the `controller_filter`), the adapter's per-target row matching, and the three reproduce queries
(`_oom_reproduce_query`, `_memory_reproduce_query`, the restart one), which filter `ControllerName ==
name` today. Match rule, in the query and in Python alike: `ControllerName == name`, or
`ControllerKind == "ReplicaSet"` and `ControllerName` matches `^<name>-[a-z0-9]+$` (KQL `matches
regex`, with the name regex-escaped; it comes from configuration only). Project `ControllerKind` so
the adapter can apply the same rule. Keep one query. Add any new column or keyword to the schema
reference in `tests/test_app_insights_query_schema_check.py`.

**Acceptance criteria.**

1. Red first: a new class `DeploymentTargetTest` in `tests/test_resource_pressure.py` fails on HEAD.
2. `DeploymentTargetTest`: with target `{namespace: prod, name: api}`, an OOM row with
   `ControllerKind: ReplicaSet`, `ControllerName: api-7d9f8c6b5` files one `oom-killed` for `api`;
   `ControllerName: api` (kind `StatefulSet`) also matches; `api-worker-5c4b3a2d1` (kind
   `ReplicaSet`) does not match `api` and does match a target named `api-worker`; a row in another
   namespace does not match. The built query contains the ReplicaSet rule and no exact-only
   `ControllerName in (...)` filter; every reproduce query uses the same rule.
3. `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
   `tests.test_app_insights_query_schema_check`, `tests.test_app_insights_workspace_schema`,
   `tests.test_app_insights_adapters`, `tests.test_monitor_cli`.

**Do not touch.** Lint, docs, rules (T03, T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** If `api` and `api-worker` cannot be told apart by the hash rule (a hash
segment that looks like a name segment), block with the counterexample rather than guessing.
