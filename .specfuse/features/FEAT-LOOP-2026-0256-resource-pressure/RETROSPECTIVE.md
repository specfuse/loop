<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0256, the `resource-pressure` monitoring check and the runtime-metrics rule

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the six clauses in `GATE-01.md` has a test class that
asserts it against the stub transport, the feature oracle passes (61 tests), and no `unittest.skip`
survives in the three modules the close names. Reading the adapter, the lint and the rule against each
clause found nothing that contradicts one. Clause 6 rests on the operator's T05 evidence, which this
session could not re-observe (the live class skips without a workspace); it is listed under what the loop did
not verify. Three proof gaps found by mutation probe, none a contradiction, are in `FOLLOW-UPS.md`; under
`GATE-01.md` they do not make the verdict `not_met`.

## Measurements

Run in this close (first), fresh, at `8d39480a`. The probe scratch copy lived under `$TMPDIR` and was
removed afterwards; no source or test file in the checkout was edited. No git command changed anything.

carried forward: 0 criteria, re-measured: 22

Fifteen criteria were re-measured and recorded `pass`, `narrow`, in `GATE-01-CRITERIA.md`, each with the
module list that proves it. Five are the "red first" criteria (T01#1, T02#1, T03#1, T04#1, T06#1): the test
files they name now exist and pass, and that they failed before the change cannot be reproduced without
reverting production code, which this close may not touch. T03's own note records that its red step was
not observed. T05#1 and T05#2 are the human unit's, recorded below. All seven stay `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_resource_pressure -v -b`: exit 0, `Ran 61 tests`, `OK`, no skips. That
module covers clauses 1 to 5's behaviour; clause 5's lint, rule and docs parts live in other modules, so
each was also run.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_resource_pressure tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_app_insights_adapters tests.test_monitor_cli tests.test_lint_monitoring tests.test_backlog_stalled_adapter tests.test_heartbeat_adapter -b` | exit 0, `Ran 217 tests`, `OK (skipped=1)`; the one skip is `TestBuiltInQueriesRunAgainstLiveWorkspace` (opt-in, below) |
| `python3 -m unittest tests.test_lint_monitoring_resource_pressure tests.test_resource_pressure tests.test_lint_monitoring tests.test_lint_monitoring_heartbeat_keys tests.test_scaffold_data_in_sync -b` | exit 0, `Ran 135 tests`, `OK` |
| `python3 -m unittest tests.test_runtime_metrics_rule tests.test_scaffold_data_in_sync tests.test_heartbeat_emission_contract -b` | exit 0, `Ran 12 tests`, `OK` |
| `python3 -m unittest tests.test_monitoring_example -b` | exit 0, `Ran 9 tests`, `OK` |
| `python3 -m unittest tests.test_app_insights_query_schema_check.TestBuiltInQueriesRunAgainstLiveWorkspace -v -b` in this session | exit 0, `Ran 0 tests`, `OK (skipped=1)`: `SPECFUSE_LIVE_TESTS` is not set, as expected; not a measurement of clause 6 |
| `grep -nE "skip\|Skip"` over `tests/test_resource_pressure.py`, `tests/test_lint_monitoring_resource_pressure.py`, `tests/test_runtime_metrics_rule.py` | two matches, both the word `skipped` in `test_resource_pressure.py` lines 105 and 114 (`_process_check`'s second return value, asserted empty); no `unittest.skip`, `skipIf`, `skipUnless` or `skipTest` |
| `diff` of the canonical and packaged copies of `design-for-diagnosis.md`, `monitoring-schema.md`, `monitoring.yml.example` | each exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir> --closing` | exit 0, `CLOSING-READY` (run after `RETROSPECTIVE.md`, `FOLLOW-UPS.md`, `LEARNINGS-pending.md` and the criteria states were written) |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 with the two `FEAT-LOOP-2026-0256-*.md` fragments in `changelog.d/` |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this session.
The driver's broad run of 2026-12-25 01:24:31 UTC (`GATE-01.md` `broad_run`, `events.jsonl` index 316)
reports `ok: true` with no failing gate; the `tests` log of that run reads `Ran 5989 tests`, `OK (skipped=4)`.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, check type and dispatch | `DispatchTest` (`tests/test_resource_pressure.py`): the type is in `CHECK_TYPES`, the CLI resolves the adapter for Azure, one `run_query` per check run, the query reads Container Insights over the window; `DeploymentTargetTest`: `api-<hash>` of kind `ReplicaSet` and a controller named exactly `api` match, `api-worker-<hash>` and another namespace do not, name metacharacters are escaped | yes |
| 2, `oom-killed` | `OomKilledTest`: a kill 10 minutes ago files one finding, 2 hours ago or another reason files nothing, two pods are one finding naming both, a repeated snapshot is not a second pod, `window` at check and target level | yes |
| 3, `memory-near-limit` | `MemoryNearLimitTest`: 0.90 for the whole span files one with peak and limit in MiB, one 0.80 sample files nothing, a sample exactly at the ratio counts, no limit, a zero limit or no sample in the span files nothing | yes |
| 4, `restart-loop` | `RestartLoopTest`: 2 to 5 files one with the count, 2 to 4 files nothing, `CrashLoopBackOff` files one regardless of count, restarts before the window do not count | yes |
| 5, findings and configuration | shape and fingerprints: `ArtifactShapeTest` and `ThresholdOverrideTest.test_the_three_classes_on_one_workload_are_three_fingerprints`; context, thresholds and no severity: `ArtifactShapeTest`, `MemoryNearLimitTest`, `RestartLoopTest`; the four keys at check and target level: `ThresholdOverrideTest`; lint: `ResourcePressureLintTest` (`tests/test_lint_monitoring_resource_pressure.py`); the rule: `RuntimeMetricsRuleTest` (`tests/test_runtime_metrics_rule.py`); the query-schema reference: `TestBuiltInQueriesMatchWorkspaceSchema` over five `resource-pressure` entries; docs: `MonitoringExampleTests.test_doc_and_validator_agree` | yes; the docs test asserts the check type is in the table, not that the three classes and four keys are named (proof gap, `FOLLOW-UPS.md`) |
| 6, live parse | `TestBuiltInQueriesRunAgainstLiveWorkspace` (`tests/test_app_insights_query_schema_check.py`), run by the operator in T05 | not re-observed here, see below |

T05's `evidence` reads "Operation ran successfully with my az account". It carries no date and does not
quote the unittest line, so it does not by itself show the class ran and was not skipped. The unit was
marked `done` in the commit of 2026-12-24 16:11 -0500, and `git diff` from that commit to this tree changes
no file under `specfuse/monitor`, `tests` or `docs`, so the query T05 ran is the query now in the tree. The
only later edits to a gate surface are one line each in the two copies of `design-for-diagnosis.md` and
the `tests` gate timeout in `.specfuse/verification.yml`.

Clauses read in the code: a target matches a controller named `name`, or of kind `ReplicaSet` named
`name-<[a-z0-9]+>`, in its own namespace (`_is_workload_controller`); a kill counts when the last termination
reason is `OOMKilled` and the finish time is at or after the window start; `memory-near-limit` needs every
sample since the sustain start at or above `ratio * limit` and a positive limit; `restart-loop` is a rise of
`max_restarts` or more across the window's snapshots, or a latest snapshot in `CrashLoopBackOff`; each
finding is built through `FailureArtifact.from_target` with signature `resource-pressure:{namespace}/{name}`;
one `run_query` per run; the lint rules in `lint_monitoring.py` match the clause's five cases. Nothing in this
reading contradicts a clause.

### Mutation probe

One text substitution each in a scratch copy of `specfuse/`, `tests/`, `docs/`, `scripts/` and the rules, then
`tests.test_resource_pressure`, `tests.test_lint_monitoring_resource_pressure` and
`tests.test_runtime_metrics_rule` with `PYTHONDONTWRITEBYTECODE=1`. "Caught" means the run exited non-zero.
The unmodified scratch copy exited 0 before and after the probes.

| Substitution | Result |
|---|---|
| default `memory_ratio` 0.85 to 0.80; `max_restarts` 3 to 4; `window` 1h to 2h; `sustain` 30m to 20m | each caught |
| restart threshold `>=` to `>`; ratio `>=` to `>`; `all` samples to `any`; a kill before the window still counts; the `OOMKilled` reason not checked | each caught |
| a zero limit treated as a limit; the sustain span not applied; `CrashLoopBackOff` ignored; MiB computed as 1000 x 1000 | each caught |
| the signature loses the namespace; the ReplicaSet rule drops its kind check; the hash rule becomes a prefix match; the namespace not compared; a target's `memory_ratio` no longer wins over the check's | each caught |
| the KQL regex does not escape the workload name | caught |
| lint accepts `memory_ratio` 0, above 1; accepts `max_restarts` 0 | each caught |
| lint accepts a boolean `max_restarts` | survived, exit 0 (proof gap) |
| lint accepts a boolean `memory_ratio` | survived, exit 0 (proof gap) |
| the Python twin of the controller rule does not escape the name (`_is_workload_controller`) | survived, exit 0 (proof gap) |
| the rule heading renamed, or the Node example removed, in the canonical copy | each caught |
| both copies of the schema doc stripped of the class names and the four keys | `test_doc_and_validator_agree` still passed (proof gap) |

The doc probe's scratch copy lacked files other tests read, so three unrelated tests failed there for that
reason; the doc test itself was the one that passed. All three survivors have correct code: the lint does
reject a boolean (`isinstance(.., bool)`), the Python twin is used only for the in-process match and the KQL
twin is escaped and tested, and the doc does name the classes and keys (read in both copies).

## What the loop did NOT verify

- Findings from a real OOM kill (`PLAN.md` post-merge checklist). Every test feeds rows to a stub
  transport. On the consumer that motivated #3729, a monitor run over its API workload must file `oom-killed`
  for a real kill with pod names and the last kill's time, and the consumer drops its hand-written invariant.
  Nothing observes the real shape of `ContainerLastStatus`, of the `Perf` join on pod UID and container, or
  of a Deployment's ReplicaSet names in real Container Insights data.
- Clause 6, in this session. The live class skips here; the operator's T05 evidence says the operation ran
  successfully but has no date and does not quote the test line, so whether the class ran rather than skipped
  rests on that sentence. `| take 0` checks that Log Analytics parses and resolves the query, not that it
  returns the right rows.
- Whether the live parse covered the three reproduce queries and the named-workloads form. The built-in
  query table lists them, so the class should have run each; the evidence does not say.
- That the "red" half of each "red, then green" criterion held (see Measurements); T03 says its red step was
  not observed.
- The full broad tier in this session (see Measurements).
- Memory samples that arrive at a coarse interval, or a container whose `Perf` counter names differ by
  Container Insights version: the tests fix the counter names at `memoryWorkingSetBytes` and
  `memoryLimitBytes`.

## Consumer-visible contract changes

All added; one changelog entry each in `changelog.d/`, tracing to `FEAT-LOOP-2026-0256` and citing #3729.

1. The `resource-pressure` check type in `monitoring.yml`: `targets` of `{namespace, name}`, the failure
   classes `oom-killed`, `memory-near-limit` and `restart-loop`, the signature
   `resource-pressure:{namespace}/{name}`, the optional keys `window`, `sustain`, `memory_ratio` and
   `max_restarts` at check and target level, and the matching `monitor-lint` rules (added; #3729).
2. The rule "A container workload exports its runtime's memory metrics" in `design-for-diagnosis.md`, which
   consumers receive through the packaged rules copy (added; #3729).

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are the `cost_usd` in `events.jsonl`'s `task_completed` events (indices 32, 65, 97, 133 and 165 for
T01, T02, T03, T04 and T06).

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 5.50 | 0.53 | 1 |
| T02 | 5.00 | 0.70 | 1 |
| T03 | 3.50 | 0.25 | 1 |
| T04 | 2.50 | 0.12 | 1 |
| T06 | 3.50 | 0.24 | 1 |
| T05 (human) | 0.00 | 0.00 | 0 |
| G1-CLOSE, this run | 5.00 | not yet recorded | 1 (this one) |
| **Total** | **25.00** | **1.85 before this run** | |

The unit plans add up to 25.00, matching `planned_cost_usd` in `PLAN.md`; the gate budget is 31.00. Spend
before the close is 1.85, 7% of the plan. This run's own cost is not in `events.jsonl` at the time of
writing (its `agent_session_started` is index 340); even at the full 5.00 the feature reaches 6.85, under
both figures. Nothing went over plan on units. The off-plan signals are not cost: T06 was added after review
of T01 and T02, and two broad runs failed before the third passed.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` and `coverage` | 2 | 2026-12-25 00:27 UTC: the full suite timed out at its 1800 s ceiling with no failing test (`tests` reported under the driver's `#207` signature, `coverage` as `no_gate_marker`) while the machine was loaded by unrelated work; the operator raised `timeout_seconds` to 2700 in `.specfuse/verification.yml` and reopened the gate. 00:55 UTC: `tests` failed with `failures=1` in `test_rule_names_no_stack_specific_identifier`, because T04's rule named an exporter product; the operator reworded it in both copies (`837e5314`). The 01:24 UTC run passed (5989 tests, 1636 s). No unit's attempt count was charged |
| terminal judge-editing stop | 1 | The gate diff changed `design-for-diagnosis.md` (both copies) and `.specfuse/verification.yml`, files the judge relies on, so the close was refused until the operator recorded `judge_edit_acknowledged` in this unit's frontmatter (index 339) |
| plan amendment | 1 | T06 was added after review of T01 and T02 because Container Insights reports a Deployment's pods under their ReplicaSet; decision 1 of `PLAN.md` records it |
