---
feature_id: FEAT-LOOP-2026-0256
title: Monitoring resource-pressure check — OOM kills, memory near limit, restart loops — and a runtime-metrics emission rule
slug: resource-pressure
branch: feat/FEAT-LOOP-2026-0256-resource-pressure
roadmap_goal: A component on a container platform that is OOM-killed, sits near its memory limit, or restart-loops becomes a monitoring finding with coordinates instead of silence, and components export the runtime memory metrics a diagnosis needs.
autonomy_default: auto
status: active
github_issue: 3729
planned_cost_usd: 25.00
---

# Plan: resource-pressure check

`monitoring.yml` cannot see a component running out of memory (#3729). An OOM-killed pod often
logs nothing for its in-flight requests, so every declared check stays quiet: a consumer on AKS
saw its API OOM-killed 48 times in 31 days at a 1Gi limit with no finding filed. The stop-gap is a
hand-written `invariant` over Container Insights that every consumer copies. This feature adds a
`resource-pressure` check type read from Container Insights in the component's existing
workspace, and a design-for-diagnosis rule that components export their runtime's memory metrics.

## Decisions (2026-12-22)

The roadmap detail section and #3729 answered the elicitation questions. The operator delegated
every decision to the drafter's recommendation; each is recorded here as an assumption.

1. **Workloads are `targets`**, each `{namespace, name}` where `name` is the workload's own
   name (a Deployment, StatefulSet, DaemonSet or Job), not a new `workloads` key. Container
   Insights reports a Deployment's pods under their ReplicaSet (`ControllerName` `api-7d9f8c6b5`,
   `ControllerKind` `ReplicaSet`), whose hash changes on every rollout, so a target matches a
   `ControllerName` equal to `name` or, for kind `ReplicaSet`, `name` followed by `-<hash>`
   (amended 2026-12-22, T06, after review of T01–T02). Every other per-object check
   (`heartbeat`, `dlq`, `queue-stalled`, `backlog-stalled`) declares its objects as `targets`, and
   the fingerprint coordinates (`artifact._TARGET_COORDINATE_FIELDS`), the target lint
   (`lint_monitoring._TARGET_REQUIRED_FIELDS`) and `FailureArtifact.from_target` already work on
   them.
2. **Three failure classes, one finding per (component, target, class)**: `oom-killed`,
   `memory-near-limit`, `restart-loop`; signature `resource-pressure:{namespace}/{name}`.
3. **Check-level knobs with defaults**: `window` (lookback, default `1h`), `sustain` (default
   `30m`), `memory_ratio` (default `0.85`), `max_restarts` (default `3`); any of them may be set
   per target to override. `oom-killed`: a container of the workload whose last termination
   reason is `OOMKilled` with a finish time inside `window`. `memory-near-limit`: every working-set
   sample of a container over the last `sustain` is at or above `memory_ratio` × its limit (a
   container with no limit is skipped). `restart-loop`: restarts within `window` ≥
   `max_restarts`, or a container in `CrashLoopBackOff`. No cross-run state (an ephemeral runner
   keeps none; repeated findings update one issue through the fingerprint).
4. **Data**: Container Insights tables `KubePodInventory` (status, restarts, last status) and `Perf`
   (`ObjectName == "K8SContainer"`, `memoryWorkingSetBytes`, `memoryLimitBytes`), in the workspace
   the component's telemetry already resolves to; no new credential. One query per check run.
5. **Finding context**: pod names, container, peak working set against the limit (MiB), the last
   kill's time, restart count, and a KQL query that reproduces the finding. Severity is not set by
   the check (the diagnosis rubric judges it).
6. **Live parse is a human unit before the close** (T05), as for heartbeat outcomes
   (LEARNINGS `[FEAT-LOOP-2026-0204/G1-CLOSE]`): the query runs with `| take 0` against a real
   workspace that has Container Insights. Findings from a real OOM wait for the post-merge
   checklist.
7. **The rule**: `.specfuse/rules/design-for-diagnosis.md` gains "A container workload exports its
   runtime's memory metrics" (for example .NET's `System.Runtime` meter, the JVM's memory MXBeans,
   Node's `process.memoryUsage`), because a `resource-pressure` finding shows that a pod grew but
   not what grew. This is a judge-path edit: the terminal judge-editing stop will halt before the
   close and needs the operator's `judge_edit_acknowledged`.
8. **Out of scope:** CPU throttling, node pressure, latency regressions (#3577's deferral), the
   memory-regression check (FEAT-LOOP-2026-0257), any provider other than Azure.
9. **Autonomy `auto`.**

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "KubePodInventory\|OOMKilled\|memoryWorkingSetBytes\|resource-pressure" specfuse tests docs .specfuse/rules`.
- **Verdict:** nothing reads Container Insights. Reused: the adapter shape of
  `BacklogStalledAdapter`/`HeartbeatAdapter`, `FailureArtifact.from_target`, `parse_duration_seconds`,
  the target lint, the query-schema reference test and its opt-in live class.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0256/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0256/T02
        file: WU-02-memory-and-restarts.md
        depends_on: [FEAT-LOOP-2026-0256/T01]
      - id: FEAT-LOOP-2026-0256/T03
        file: WU-03-lint-and-schema-docs.md
        depends_on: [FEAT-LOOP-2026-0256/T02]
      - id: FEAT-LOOP-2026-0256/T04
        file: WU-04-runtime-metrics-rule.md
        depends_on: [FEAT-LOOP-2026-0256/T03]
      - id: FEAT-LOOP-2026-0256/T06
        file: WU-06-deployment-replicasets.md
        depends_on: [FEAT-LOOP-2026-0256/T02]
      - id: FEAT-LOOP-2026-0256/T05
        file: WU-05-live-query-parse.md
        depends_on: [FEAT-LOOP-2026-0256/T04, FEAT-LOOP-2026-0256/T06]
      - id: FEAT-LOOP-2026-0256/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0256/T05]
```

## Post-merge checklist

- On the AKS consumer from #3729, a monitor run with a `resource-pressure` check over its API
  workload files `oom-killed` for a real kill, with pod names and the last kill's time, and the
  consumer drops its hand-written invariant.

## Notes

- Ceremony: four implementation units and one human unit: one gate, one terminal `close`.
- T01–T03 all edit `azure_app_insights.py` or the lint, so they run in sequence. The human
  unit T05 waits for every implementation unit, so the driver halts there only once.
