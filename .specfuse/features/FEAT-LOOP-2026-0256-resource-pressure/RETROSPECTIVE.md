<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0256, the `resource-pressure` monitoring check and the runtime-metrics rule

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the six clauses in `GATE-01.md` has a test class that
asserts it against the stub transport, the feature oracle passes (61 tests, re-run fresh in this re-close),
and no `unittest.skip` survives in the three modules the close names. Reading the adapter, the lint and the
rule against each clause found nothing that contradicts one. This is a re-close: the first close's judge
lowered the verdict to `not_met` because T05's evidence was undated and did not show the live class ran.
The operator has since recorded `work/FEAT-LOOP-2026-0256_T05/live-run.txt`: dated 2026-12-26T00:18:19Z, the
command, `Ran 1 test`, `OK`, exit 0, with `resource-pressure` listed among the built-in queries checked.
That closes the evidence gap named in the first close; this session still could not re-observe the live run
(no workspace here), so clause 6 rests on that recorded output and is listed under what the loop did not
verify. The three proof gaps found by mutation probe, none a contradiction, stay in `FOLLOW-UPS.md`; under
`GATE-01.md` they do not make the verdict `not_met`.

## Measurements

Run in the first close fresh at `8d39480a` (the mutation probe, below, comes from that run), and re-run in
this re-close (attempt 1 after a re-arm) at `6b6f2214`, after the branch was rebased onto `main`. No source
or test file in the checkout was edited by either run; no git command changed anything.

carried forward: 15 criteria, re-measured: 7

The 15 carried criteria are the `narrow` greens of T01#2-5, T02#2-5, T03#2-4, T04#2-3 and T06#2-3,
recorded `pass` in `GATE-01-CRITERIA.md` by the first close. Their `covers:` paths are unchanged by the
rebase: `git diff e7f056b0 HEAD` over `specfuse/monitor`, `specfuse/loop/lint_monitoring.py`, the three
test modules, the two docs and `.specfuse/rules` shows only three new unrelated docs files
(`running-under-herdr.md`, `getting-started.md`, `status-file.md`). The module lists of those criteria
were nevertheless re-run in this attempt (below) and are green.

The 7 re-measured criteria stay `unverified` except T05#1: T01#1, T02#1, T03#1, T04#1 and T06#1 are the
"red first" criteria; the test files they name now exist and pass, and that they failed before the change
cannot be reproduced without reverting production code, which this close may not touch (T03's own note
records that its red step was not observed). T05#1 is now recorded `pass` from the operator's live-run
file; T05#2 (the failure branch) does not apply, since the run succeeded, and stays `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_resource_pressure -v -b`, re-run fresh in this re-close: exit 0,
`Ran 61 tests`, `OK`, no skips. That
module covers clauses 1 to 5's behaviour; clause 5's lint, rule and docs parts live in other modules, so
each was also run.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_resource_pressure tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_app_insights_adapters tests.test_monitor_cli tests.test_lint_monitoring tests.test_backlog_stalled_adapter tests.test_heartbeat_adapter -b` | exit 0, `Ran 217 tests`, `OK (skipped=1)`; the one skip is `TestBuiltInQueriesRunAgainstLiveWorkspace` (opt-in, below) |
| `python3 -m unittest tests.test_lint_monitoring_resource_pressure tests.test_resource_pressure tests.test_lint_monitoring tests.test_lint_monitoring_heartbeat_keys tests.test_scaffold_data_in_sync -b` | exit 0, `Ran 135 tests`, `OK` |
| `python3 -m unittest tests.test_runtime_metrics_rule tests.test_scaffold_data_in_sync tests.test_heartbeat_emission_contract -b` | exit 0, `Ran 12 tests`, `OK` |
| `python3 -m unittest tests.test_monitoring_example -b` | exit 0, `Ran 9 tests`, `OK` (first close) |
| `python3 -m unittest tests.test_app_insights_query_schema_check.TestBuiltInQueriesRunAgainstLiveWorkspace -v -b` in this session | exit 0, `Ran 0 tests`, `OK (skipped=1)`: `SPECFUSE_LIVE_TESTS` is not set, as expected; not a measurement of clause 6 |
| operator's live run, `work/FEAT-LOOP-2026-0256_T05/live-run.txt` (read here, not re-run) | dated 2026-12-26T00:18:19Z at `e7f056b0`, workspace `DefaultWorkspace` (canadacentral), built-in queries `error-logs heartbeat http-status-regression backlog-stalled resource-pressure`, `test_every_built_in_query_resolves_in_the_workspace ... ok`, `Ran 1 test in 3.572s`, `OK`, exit 0; the workspace ID is a placeholder in the file |
| `grep -nE "skip\|Skip"` over `tests/test_resource_pressure.py`, `tests/test_lint_monitoring_resource_pressure.py`, `tests/test_runtime_metrics_rule.py` | two matches, both the word `skipped` in `test_resource_pressure.py` lines 105 and 114 (`_process_check`'s second return value, asserted empty); no `unittest.skip`, `skipIf`, `skipUnless` or `skipTest` |
| `diff` of the canonical and packaged copies of `design-for-diagnosis.md`, `monitoring-schema.md`, `monitoring.yml.example` | each exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir> --closing` | exit 0, `CLOSING-READY` (run after `RETROSPECTIVE.md`, `FOLLOW-UPS.md`, `LEARNINGS-pending.md` and the criteria states were written) |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 with the two `FEAT-LOOP-2026-0256-*.md` fragments in `changelog.d/` |

Re-run in this re-close: the three module lists above exit 0 with 217 tests (`OK (skipped=1)`, the live
class), 135 tests (`OK`) and 12 tests (`OK`); `tests.test_monitoring_example` was not re-run. The skip
grep over the three named modules was re-run and returns the same two `skipped` matches.

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this session.
The driver's latest broad run (`GATE-01.md` `broad_run`, `ran_at` 2026-12-26T01:47:20 UTC, tree recorded
there, after the rebase onto `main`) reports `ok: true` with an empty `failing` list.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, check type and dispatch | `DispatchTest` (`tests/test_resource_pressure.py`): the type is in `CHECK_TYPES`, the CLI resolves the adapter for Azure, one `run_query` per check run, the query reads Container Insights over the window; `DeploymentTargetTest`: `api-<hash>` of kind `ReplicaSet` and a controller named exactly `api` match, `api-worker-<hash>` and another namespace do not, name metacharacters are escaped | yes |
| 2, `oom-killed` | `OomKilledTest`: a kill 10 minutes ago files one finding, 2 hours ago or another reason files nothing, two pods are one finding naming both, a repeated snapshot is not a second pod, `window` at check and target level | yes |
| 3, `memory-near-limit` | `MemoryNearLimitTest`: 0.90 for the whole span files one with peak and limit in MiB, one 0.80 sample files nothing, a sample exactly at the ratio counts, no limit, a zero limit or no sample in the span files nothing | yes |
| 4, `restart-loop` | `RestartLoopTest`: 2 to 5 files one with the count, 2 to 4 files nothing, `CrashLoopBackOff` files one regardless of count, restarts before the window do not count | yes |
| 5, findings and configuration | shape and fingerprints: `ArtifactShapeTest` and `ThresholdOverrideTest.test_the_three_classes_on_one_workload_are_three_fingerprints`; context, thresholds and no severity: `ArtifactShapeTest`, `MemoryNearLimitTest`, `RestartLoopTest`; the four keys at check and target level: `ThresholdOverrideTest`; lint: `ResourcePressureLintTest` (`tests/test_lint_monitoring_resource_pressure.py`); the rule: `RuntimeMetricsRuleTest` (`tests/test_runtime_metrics_rule.py`); the query-schema reference: `TestBuiltInQueriesMatchWorkspaceSchema` over five `resource-pressure` entries; docs: `MonitoringExampleTests.test_doc_and_validator_agree` | yes; the docs test asserts the check type is in the table, not that the three classes and four keys are named (proof gap, `FOLLOW-UPS.md`) |
| 6, live parse | `TestBuiltInQueriesRunAgainstLiveWorkspace` (`tests/test_app_insights_query_schema_check.py`), run by the operator in T05; output in `work/FEAT-LOOP-2026-0256_T05/live-run.txt` | yes, on the operator's recorded run; not re-observed here, see below |

T05's frontmatter `evidence` still reads "Tests passed using my login as well as confirmed manually", with
no date. The gap the first close named is filled by `work/FEAT-LOOP-2026-0256_T05/live-run.txt`, which the
operator recorded: date, branch and commit (`e7f056b0`), workspace and region, the command with
`SPECFUSE_LIVE_TESTS=1`, the list of built-in queries checked (`resource-pressure` among them), the line
`test_every_built_in_query_resolves_in_the_workspace ... ok`, `Ran 1 test`, `OK` and `exit: 0`. One test
covers every built-in query, so one `ok` means the `resource-pressure` query parsed. `git diff e7f056b0 HEAD`
changes nothing under `specfuse/monitor`, `tests/test_resource_pressure.py` or
`tests/test_app_insights_query_schema_check.py`, so the query that ran is the query now in the tree. The
file is operator-supplied text; this session cannot confirm it. The workspace ID is not recorded in it.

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
- Clause 6, in this session. The live class skips here (no workspace, `SPECFUSE_LIVE_TESTS` unset), so the
  live parse rests on the operator's recorded run in `live-run.txt` (dated 2026-12-26T00:18:19Z, one test
  `ok`), which this session read but could not re-observe. `| take 0` checks that Log Analytics parses and
  resolves the query, not that it returns the right rows.
- Whether the live parse covered the three reproduce queries and the named-workloads form. The one test runs
  every built-in query; the file lists the five query names but not the reproduce queries a finding embeds.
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
T01, T02, T03, T04 and T06, and 351 for the first close run).

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 5.50 | 0.53 | 1 |
| T02 | 5.00 | 0.70 | 1 |
| T03 | 3.50 | 0.25 | 1 |
| T04 | 2.50 | 0.12 | 1 |
| T06 | 3.50 | 0.24 | 1 |
| T05 (human) | 0.00 | 0.00 | 0 |
| G1-CLOSE, first run (re-armed) | 5.00 | 1.53 | 1 |
| G1-CLOSE, this re-close | n/a (same unit) | not yet recorded | 1 |
| **Total** | **25.00** | **3.38 before this run** | |

The unit plans add up to 25.00, matching `planned_cost_usd` in `PLAN.md`; the gate budget is 31.00 and the
close frontmatter carries `cumulative_cost_usd: 1.530864` for the first run. Spend before this run is 3.38,
14% of the plan and 11% of the gate budget. This run's cost is not in `events.jsonl` at the time of writing
(its `agent_session_started` is the last event); even if it cost the full 5.00 for the close unit, the
feature reaches 8.38, under both figures. Nothing went over plan on units. The off-plan signals are not cost:
T06 was added after review of T01 and T02, four broad runs failed (two before the first close, two after its re-arm) before the last passed, and the first
close was re-armed after the judge lowered it on T05's evidence.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` and `coverage` | 2 | 2026-12-25 00:27 UTC: the full suite timed out at its 1800 s ceiling with no failing test (`tests` reported under the driver's `#207` signature, `coverage` as `no_gate_marker`) while the machine was loaded by unrelated work; the operator raised `timeout_seconds` to 2700 in `.specfuse/verification.yml` and reopened the gate. 00:55 UTC: `tests` failed with `failures=1` in `test_rule_names_no_stack_specific_identifier`, because T04's rule named an exporter product; the operator reworded it in both copies (`837e5314`). The 01:24 UTC run passed (5989 tests, 1636 s). No unit's attempt count was charged |
| terminal judge-editing stop | 1 | The gate diff changed `design-for-diagnosis.md` (both copies) and `.specfuse/verification.yml`, files the judge relies on, so the close was refused until the operator recorded `judge_edit_acknowledged` in this unit's frontmatter (index 339) |
| judge lowered close verdict | 1 | The first close recorded `met`; the judge set `not_met` (`judged` event, 2026-12-25 23:51 UTC) because T05's evidence was undated and did not show the live class ran. The operator recorded `live-run.txt` and re-armed the close (`re_arm_history` in this unit's frontmatter) |
| broad run, flaky test | 2 | After the re-arm, two broad runs (commits `19b35ec5`, `b867bc65`) failed, the first on a flaky `killpg` test unrelated to this feature; the operator rebased the branch onto `main`, which carries the de-flake (`TestObservable`), and reopened the gate; the next broad run (2026-12-26 01:47 UTC) passed |
| plan amendment | 1 | T06 was added after review of T01 and T02 because Container Insights reports a Deployment's pods under their ReplicaSet; decision 1 of `PLAN.md` records it |
