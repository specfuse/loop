---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_resource_pressure -v -b"
cost_budget_usd: 31.00
broad_run:
  tree: 0e76633d208e8be024b11dd4b77f79603c4f6137:12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:5591e372fa48b46bfbfb3739120cff353aedaeed:5b24f1240a63caa5d76c837c291e141d56bc5603:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:b64b5bb7ac8f64a69a48ab9fe13146787dd6587b:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:e6dac2a119f8b353af9cc264de20c25e12eeaf22:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-25T00:27:54.399215+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "#207: surefire failures name Class.method, not 'FAIL: test_*' — ... ok"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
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
