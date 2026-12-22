---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_resource_pressure -v -b"
cost_budget_usd: 31.00
---

# Gate 1 — the resource-pressure check files OOM, memory and restart findings

## Definition of done

Every clause has a test class in `tests/test_resource_pressure.py` (or, for clause 5, the lint,
schema-reference and contract test modules named there) that asserts its behaviour against the stub
transport. No test reaches Azure; clause 6 is the one live step.

1. **Check type and dispatch.** `resource-pressure` is in `lint_monitoring.CHECK_TYPES`, the Azure
   provider has a `ResourcePressureAdapter` the monitor CLI dispatches to, and each target is a
   `{namespace, name}` workload. The adapter runs one query per check run. A target matches pods
   whose `ControllerName` is `name`, or whose `ControllerKind` is `ReplicaSet` and whose
   `ControllerName` is `name-<hash>` (a Deployment's pods); `api` does not match `api-worker-<hash>`
   or another namespace.
2. **`oom-killed`.** A container of the target workload whose last termination reason is
   `OOMKilled` and whose finish time is inside `window` (default `1h`) files one `oom-killed`
   finding; one finished before `window`, or terminated for another reason, files nothing. Two
   kills of the same workload in one run are one finding naming both pods.
3. **`memory-near-limit`.** A container whose every working-set sample over the last `sustain`
   (default `30m`) is at or above `memory_ratio` (default `0.85`) × its memory limit files one
   `memory-near-limit`; one sample below the ratio in that span files nothing; a container with no
   limit, or with no samples in the span, files nothing.
4. **`restart-loop`.** Restarts within `window` at or above `max_restarts` (default `3`), or a
   container whose current status reason is `CrashLoopBackOff`, files one `restart-loop`; fewer
   restarts and no crash loop file nothing.
5. **Findings and configuration.** Each class has its own `failure_class` and the signature
   `resource-pressure:{namespace}/{name}`, built through `FailureArtifact.from_target`, so the three
   classes and two workloads fingerprint apart. Each finding's context names the pods, the
   container, the peak working set and the limit in MiB (memory classes), the last kill's time
   (`oom-killed`), the restart count (`restart-loop`), the thresholds applied, and a KQL query that
   reproduces it; the check assigns no severity. `window`, `sustain`, `memory_ratio` and
   `max_restarts` are accepted at check level and per target (target wins). `lint_monitoring`
   reports, naming the key, a `resource-pressure` check without `targets`, a target without
   `namespace` or `name`, a `window` or `sustain` that is not a valid duration, a `memory_ratio`
   that is not a number in (0, 1], and a `max_restarts` that is not an integer ≥ 1.
   `docs/concepts/monitoring-schema.md` (and its packaged copy) documents the check;
   `.specfuse/rules/design-for-diagnosis.md` (and its packaged copy) has the runtime-memory-metrics
   rule; the query-schema reference covers every table and column the query reads.
6. **Live parse.** The built-in `resource-pressure` query runs with `| take 0` against a real Log
   Analytics workspace that has Container Insights, without error
   (`TestBuiltInQueriesRunAgainstLiveWorkspace`), recorded by T05.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: a new check type; no existing
  configuration changes behaviour.
- **Flag-scope table (§3).** None.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- No unit runs against Azure; T05 is a human unit.

## Reflection notes

<written by the human at review time>
