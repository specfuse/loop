---
feature_id: FEAT-LOOP-2026-0257
title: Monitoring memory-regression check — a release's working set against the previous release's at the same pod age
slug: memory-regression
branch: feat/FEAT-LOOP-2026-0257-memory-regression
roadmap_goal: A release that makes a component's pods use markedly more memory than the previous release's pods at the same age becomes one monitoring finding naming both versions, while that release is still fresh.
autonomy_default: auto
status: active
github_issue: 3729
planned_cost_usd: 20.00
---

# Plan: memory-regression check

A leak-like climb (a pod at about 300Mi at start, 700Mi two hours later, then creeping toward its
limit over days) is introduced by some release, and nothing ties it back to that release (#3729).
`resource-pressure` (FEAT-LOOP-2026-0256) reports the symptom once it nears the limit; it does not
say which deploy caused it. This feature adds a deploy-aware `memory-regression` check type that
compares a new version's pods with the previous version's pods at the same age.

## Decisions (2026-12-26)

The roadmap detail section and #3729 answered the elicitation questions. The operator picked
decision 1; every other decision is the drafter's recommendation, recorded here as an assumption.

1. **A pod's version comes from the application's own telemetry (operator's pick, option A).**
   `deploy_signal: {kind: app-version}`, the same block and lint as `http-status-regression` and
   `dependency-regression`. A pod is joined to its version through the App Insights role instance:
   the component's rows in `AppRequests`, `AppDependencies` and `AppTraces` (`AppRoleName ==
   <component>`) give each `AppRoleInstance` its `AppVersion`, and a Container Insights pod whose
   `KubePodInventory.Name` equals that role instance carries that version. A version's deployment
   time is its first sighting in those rows, as in the other deploy checks. Rejected: Kubernetes
   ReplicaSets (Deployments only, findings name a hash) and image tags (`ContainerInventory`, not
   always collected, nothing for `:latest`). The join depends on the SDK reporting the pod name as
   the role instance (the Kubernetes default); when it matches nothing the check says so in the run
   summary instead of staying silent (decision 7).
2. **Measurement.** A pod's working set at age `at_age` is the median of its
   `memoryWorkingSetBytes` samples (`Perf`, `ObjectName == "K8SContainer"`) in
   `[created + at_age, created + at_age + 15m)`, `created` being `KubePodInventory`'s
   `PodCreationTimeStamp`, summed over the pod's containers, or only the container named by the
   optional `container` key. A pod with no sample in that slice is left out. A version's value is
   the median over its measured pods.
3. **Which releases are compared.** The new version is evaluated once, in the first run after
   `window_after_deploy` has elapsed since its first sighting, and not again once the environment's
   watermark has passed that point (the rule `_evaluable_deployment` applies, #3692). Its pods are
   those created at or after its first sighting. The previous version is the one with the latest
   first sighting before it that has at least one measured pod in the lookback (7 days, the other
   deploy checks' `_REGRESSION_LOOKBACK`). `at_age` must not exceed `window_after_deploy`, or no pod
   could reach it in time (lint).
4. **Firing.** The new median is at least `ratio` × the previous median **and** at least
   `min_delta` more. Defaults: `at_age` `2h`, `ratio` `1.3`, `min_delta` `64Mi`. Comparing at equal
   age is what separates "this release uses more" from "pods grow during warm-up": a release whose
   pods start higher but match the previous one at `at_age` stays quiet.
5. **One finding per component.** `check_type` `memory-regression`, `failure_class`
   `memory-regression`, a signature with no version in it, so a component that regresses on several
   releases keeps one issue, updated per regressing release and naming the newest. The finding's
   context: both versions and the new one's first sighting, `at_age`, each version's median in MiB
   and pod count, the ratio and delta against the thresholds, up to five of the new version's pods
   with their values, and a KQL query that reproduces the measurement. No severity is set.
6. **One query per check run**, built only from configuration (component, `at_age`,
   `window_after_deploy`, `container`, the fixed lookback and slice), never from returned rows; the
   comparison arithmetic is the adapter's. Workspace: the component's telemetry binding; no new
   credential.
7. **No silent check.** When the component has versions in its telemetry over the lookback but no
   Container Insights pod matches any of its role instances, the run summary prints a skip line for
   the check naming that cause (the summary's existing skip lines, `monitor/cli.py`).
8. **Live parse is a human unit before the close** (T04), as in FEAT-LOOP-2026-0256
   (LEARNINGS `[FEAT-LOOP-2026-0204/G1-CLOSE]`).
9. **Out of scope:** CPU, latency, a growth-rate (slope) test inside one release, ReplicaSet or
   image-tag version sources, any provider other than Azure.
10. **Autonomy `auto`.** No judge path is edited: `lint_monitoring.py` is a non-judge module
    (`arm_eval.NON_JUDGE_MODULES`), and the docs and example are not judge paths.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "memory-regression\|PodCreationTimeStamp\|AppRoleInstance\|_deployment_windows\|_evaluable_deployment" specfuse tests docs`.
- **Verdict:** no memory comparison across releases exists. Reused: `_check_deploy_window` (lint of
  `deploy_signal` / `window_after_deploy`), `_REGRESSION_LOOKBACK` and the watermark rule of
  `_evaluable_deployment`, the Container Insights `Perf` instance parsing of
  `_resource_pressure_query`, the one-finding-per-pattern shape of `HttpStatusRegressionAdapter`,
  the query-schema reference test and its opt-in live class.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0257/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0257/T02
        file: WU-02-comparison-rules.md
        depends_on: [FEAT-LOOP-2026-0257/T01]
      - id: FEAT-LOOP-2026-0257/T03
        file: WU-03-lint-and-schema-docs.md
        depends_on: [FEAT-LOOP-2026-0257/T02]
      - id: FEAT-LOOP-2026-0257/T04
        file: WU-04-live-query-parse.md
        depends_on: [FEAT-LOOP-2026-0257/T03]
      - id: FEAT-LOOP-2026-0257/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0257/T04]
```

## Post-merge checklist

- On the AKS consumer from #3729, a monitor run with a `memory-regression` check over its API
  component, after a release, either stays quiet with no skip line (the role-instance join matched)
  or files a finding naming both versions.

## Notes

- Ceremony: three implementation units and one human unit: one gate, one terminal `close`.
- T01–T03 all edit `azure_app_insights.py` or the lint, so they run in sequence. The human unit T04
  waits for every implementation unit, so the driver halts there only once.
