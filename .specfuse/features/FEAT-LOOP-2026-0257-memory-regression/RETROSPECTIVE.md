<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0257, the `memory-regression` monitoring check

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the six clauses in `GATE-01.md` has a test class that
asserts it against the stub transport, the feature oracle passes (42 tests, re-run fresh in this session),
and no `unittest.skip` survives in `tests/test_memory_regression.py` or
`tests/test_lint_monitoring_memory_regression.py`. Reading the adapter, the lint and the docs against each
clause found nothing that contradicts one. Clause 6 rests on the operator's recorded live run
(`work/FEAT-LOOP-2026-0257_T04/live-run.txt`), which this session read but could not re-observe. A
mutation probe over 43 substitutions found five that no test catches (four proof gaps), and reading the doc
test found a fifth; each has correct code behind it and is recorded in `FOLLOW-UPS.md`, which under `GATE-01.md`
does not make the verdict `not_met`.

## Measurements

First close of this gate (attempt 1), run fresh in this session on the checkout at HEAD `bd0c9301`. No source
or test file was edited; the mutation probe ran in a scratch copy outside the repository.

carried forward: 0 criteria, re-measured: 18

### feature_oracle: PASS

`python3 -m unittest tests.test_memory_regression -v -b`, fresh in this session: exit 0, `Ran 42 tests`,
`OK`, no skips.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_lint_monitoring_memory_regression tests.test_lint_monitoring tests.test_monitoring_example tests.test_app_insights_query_schema_check tests.test_monitor_cli -b` | exit 0, `Ran 141 tests`, `OK (skipped=1)`; the one skip is `TestBuiltInQueriesRunAgainstLiveWorkspace` (opt-in, `SPECFUSE_LIVE_TESTS` unset here), so it is not a measurement of clause 6 |
| `grep -nE "unittest.skip\|skipIf\|skipUnless\|SkipTest"` over `tests/test_memory_regression.py` and `tests/test_lint_monitoring_memory_regression.py` | exit 1, no match |
| `diff docs/concepts/monitoring-schema.md specfuse/loop/data/docs/concepts/monitoring-schema.md` | identical; both name `memory-regression` in the check table (line 101) and in the `targets` table (line 199, forbidden) |
| operator's live run, `work/FEAT-LOOP-2026-0257_T04/live-run.txt` (read here, not re-run) | dated 2026-12-26T17:11:30Z at `1981b50a`, workspace `DefaultWorkspace` (canadacentral), the five tables resolved, `NoSuchTable123` gave `BadArgumentError`, built-in queries checked include `memory-regression` and `memory-regression reproduce`, `test_every_built_in_query_resolves_in_the_workspace ... ok`, `Ran 1 test in 8.287s`, `OK`, exit 0; the workspace ID is a placeholder in the file |
| `git diff 1981b50a HEAD` over `specfuse`, `tests`, `docs` and the monitoring example | empty: the query that ran live is the query now in the tree |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 with `changelog.d/FEAT-LOOP-2026-0257-a-new-memory-regression-check-type-in-mo.md` present |
| `python3 .specfuse/scripts/lint_plan.py <feature dir> --closing` | run last, after `RETROSPECTIVE.md`, `FOLLOW-UPS.md`, `LEARNINGS-pending.md` and the `verdict` were written; result recorded in the unit's `RESULT` block |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this session.
The driver's broad run for this gate (`GATE-01.md` `broad_run`, `ran_at` 2026-12-26T17:29:49 UTC) reports
`ok: true` with an empty `failing` list. `events.jsonl` carries 45 `gate_started`, `gate_finished` and
`gate_result` events, all `ok`: three narrow rounds (one per implementation unit) and one broad round.

The "red first" criteria (T01#1, T02#1, T03#1) stay `unverified`: the test files exist and pass, and that
they failed before the change cannot be reproduced without reverting production code, which this close may
not touch. T04#2 (the failure branch) does not apply, since the live run succeeded.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, check type and dispatch | `DispatchTest` (`tests/test_memory_regression.py`): the type is registered, the CLI resolves the adapter for Azure, a check run makes exactly one query built from configuration, the check-level keys reach the adapter. The query's own join keys are not asserted (proof gap) | yes, see the join gap in `FOLLOW-UPS.md` |
| 2, measurement at equal age | `EqualAgeTest`: a pod's value is the median of the samples in its slice, the slice is half-open and follows `at_age`, samples outside it are ignored, containers are summed or only the configured one is read, a pod with no sample in the slice is left out, a release higher early but equal at `at_age` files nothing | yes; the version-level median is not separated from a mean (proof gap) |
| 3, release selection | `ReleaseSelectionTest`: a release whose window has not elapsed files nothing, one ending exactly at the reference is evaluated, one at or before the watermark files nothing, pods created before the first sighting do not count, the previous version is the latest earlier one with a measured pod, a pod reporting two versions is left out, the newest of two regressing releases is named | yes |
| 4, firing | `ThresholdTest` and `RegressionFiresTest`: exactly `ratio` and exactly `min_delta` fires, just under either does not, defaults `2h`, `1.3` and 64 MiB, `ratio`, `min_delta` (bytes, `Ki`, `Mi`, `Gi`), `at_age` and `container` configurable | yes; the default `min_delta` is not isolated from the default `ratio` (proof gap) |
| 5, findings, configuration and docs | shape: `ArtifactShapeTest` (types, a signature with no version, two components fingerprint apart, context fields, at most five pods, no severity); skip line: `NoMatchingPodTest` (one skip record, the summary line, no skip when pods match, none for matched pods without a slice sample, none for no rows); lint: `MemoryRegressionLintTest` (`tests/test_lint_monitoring_memory_regression.py`) with a rejecting case per rule, naming the key, and the repo example still clean; docs: `MonitoringExampleTests.test_doc_and_validator_agree`; query-schema reference: `TestBuiltInQueriesMatchWorkspaceSchema` over the `memory-regression` and `memory-regression reproduce` entries, and the schema lists `AppRoleInstance`, `AppVersion`, `PodCreationTimeStamp`, `PodUid`, `InstanceName` and `CounterValue` | yes; the lint accepts a `Ti` quantity and no test refuses it, and the docs test compares only the set of check types with `CHECK_TYPES`, so the keys, defaults and skip line the doc names are not asserted (two proof gaps) |
| 6, live parse | `TestBuiltInQueriesRunAgainstLiveWorkspace` (`tests/test_app_insights_query_schema_check.py`), run by the operator in T04; output in `work/FEAT-LOOP-2026-0257_T04/live-run.txt` | yes, on the operator's recorded run; not re-observed here, see below |

T04's frontmatter `evidence` is one undated sentence ("La validation faite en ligne est acceptable"). The gap
that would leave, as in the previous feature's first close, is filled by `live-run.txt`: date, branch and
commit, workspace and region, the command with `SPECFUSE_LIVE_TESTS=1`, the list of built-in queries
(`memory-regression` and its reproduce query among them), the `ok` line, `Ran 1 test`, `OK` and `exit: 0`.
One test covers every built-in query, so one `ok` means the `memory-regression` query parsed. The file is
operator-supplied text; this session cannot confirm it.

Clauses read in the code: the query joins the component's rows in `AppRequests`, `AppDependencies` and
`AppTraces` (`AppRoleName`, `AppVersion`, `AppRoleInstance`) to `KubePodInventory` by pod name and to `Perf`
by pod UID taken from `InstanceName`; a pod's value is the sum over containers (or the configured one) of the
median of its samples in `[created + at_age, created + at_age + 15m)`; a release is skipped while
`first_seen + window_after_deploy` is after the reference time and once the watermark has reached it; a pod
counts for a version only when created at or after that version's first sighting, and a pod reporting two
versions counts for neither; the previous release is the latest earlier one with a median; a release fires
when `new >= ratio * old` and `new - old >= min_delta`, and the loop keeps the newest firing one; the
signature is the constant `memory-regression`, so no version and no component in the string (the component
is carried by the artifact); the skip reason is set when rows carry versions and none carries a joined pod;
the lint rules in `_check_memory_regression` match the clause's sentence. Nothing in this reading contradicts
a clause.

### Mutation probe

43 one-line substitutions, each in a scratch copy of `specfuse/`, `tests/`, `docs/` and `scripts/`, run against
`tests.test_memory_regression`, `tests.test_lint_monitoring_memory_regression`, `tests.test_lint_monitoring`,
`tests.test_app_insights_query_schema_check`, `tests.test_monitor_cli` and three tests of
`tests.test_monitoring_example`, with `PYTHONDONTWRITEBYTECODE=1`. "Caught" means the run exited non-zero. The
unmodified scratch copy exited 0 before and after the probes (the first attempt failed its baseline because the
scratch copy lacked `pyproject.toml` and an example file; its results were discarded and the run repeated).

| Substitution | Result |
|---|---|
| the three defaults (`ratio`, `at_age`, `min_delta`), the 15 minute slice, the five-pod cap | `ratio`, `at_age`, slice and cap each caught; default `min_delta` 64Mi to 32Mi survived (proof gap) |
| ratio `>=` to `>`; `min_delta` `>=` to `>`; the delta condition dropped; the window check `>` to `>=`; the watermark `<=` to `<`; the newest regressing release replaced by the oldest | each caught |
| slice start made exclusive; slice end made inclusive; pods created before first sighting counted; two-version pod kept; pod median to mean; container filter dropped; previous version = any earlier or the earliest | each caught |
| version median to mean | survived (proof gap) |
| the signature carries the version; the `failure_class` changed; a severity set; no skip line; the skip reason text changed | each caught |
| the query drops `AppTraces`; drops `AppDependencies`; the `Perf` join key changed; the `KubePodInventory` join key changed | the two table drops caught; the two join-key changes survived (proof gap: the stub transport does not evaluate KQL and the live parse does not check join semantics) |
| `Mi` computed as 1000 x 1000; the adapter accepts a boolean `min_delta` or `ratio` | `Mi` caught; the two adapter booleans survived, but the lint refuses them first and they are outside the clause's sentence, so not recorded as gaps |
| lint: `ratio` `> 1` to `>= 1`; `at_age` longer than the window to `>=`; that check removed; `container` blank accepted; the deploy-block check removed; `memory-regression` removed from the targetless set; a boolean `min_delta` accepted | each caught |
| lint: a `Ti` quantity accepted | survived (proof gap) |
| lint: a negative `min_delta` accepted; a boolean `ratio` accepted | survived, but equivalent: the monitoring loader returns `-1` and `true` as strings, and `True > 1` is false, so neither guard can be reached with a file-loaded value |
| both copies of the schema doc stripped of the check name | caught (the doc test compares the check-type set); stripping only the keys and defaults from the `memory-regression` row was not probed, and the test would not see it: read, not measured |

One earlier survivor, the window check `>` to `>=`, was a probe artifact: the first occurrence of that text is in
an earlier function. Applied to the right line it is caught by
`test_a_release_whose_window_ends_exactly_at_the_reference_is_evaluated`. The same first-occurrence slip hid
the lint substitutions until they were re-run scoped to `_check_memory_regression`.

## What the loop did NOT verify

- A finding from a real regressing release (`PLAN.md` post-merge checklist). Every test feeds rows to a stub
  transport. Nothing observes a real release that raised its pods' working set, nor the real values of
  `PodCreationTimeStamp`, of `Perf` samples at a pod's age, or of how many pods a real rollout creates.
- The role-instance join on a real consumer (`PLAN.md` post-merge checklist). The whole check depends on the
  SDK reporting the pod name as `AppRoleInstance`. The live parse proves the query resolves its tables and
  columns, not that any real role instance equals any real pod name. On the consumer from #3729 a run over its
  API component must either stay quiet with no skip line (the join matched) or file a finding naming both
  versions; the skip line exists to say so when it does not.
- Clause 6, in this session. The live class skips here (`SPECFUSE_LIVE_TESTS` unset, no workspace), so the
  live parse rests on the operator's recorded run in `live-run.txt` (dated 2026-12-26T17:11:30Z, one test
  `ok`), which this session read but could not re-observe. `| take 0` checks that Log Analytics parses and
  resolves the query, not that it returns the right rows. T04's own `evidence` field is an undated sentence;
  the date and output are in the file.
- The join semantics of the query (pod name to `KubePodInventory.Name`, pod UID to `Perf`): no test asserts
  the join keys, and the probe changed both without a failure (`FOLLOW-UPS.md`).
- That the "red" half of each "red, then green" criterion held (see Measurements).
- The full broad tier in this session (see Measurements).
- Memory samples that arrive at a coarse interval (fewer than one in the 15 minute slice), a pod restarted
  inside the slice, or a Container Insights version whose `Perf` instance names do not end
  `/<PodUid>/<ContainerName>`: the tests fix that shape.

## Consumer-visible contract changes

All added; one changelog entry in `changelog.d/`, tracing to `FEAT-LOOP-2026-0257` and citing #3729.

1. The `memory-regression` check type in `monitoring.yml`: requires `deploy_signal` (`kind: app-version`) and
   `window_after_deploy`; optional `at_age` (default `2h`, not longer than `window_after_deploy`), `ratio`
   (default `1.3`, greater than 1), `min_delta` (default `64Mi`; bytes or `<integer>Ki|Mi|Gi`) and `container`;
   `targets` is refused; `monitor-lint` reports each bad key by name; the finding has `check_type` and
   `failure_class` `memory-regression`, a signature with no version, and no severity (added; #3729).
2. The run-summary skip line `<env>/<component>: skipped memory-regression — the component has versions in its
   telemetry but no Container Insights pod matches any of its role instances (the SDK must report the pod name
   as AppRoleInstance)` (added; #3729).

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are the `cost_usd` in `events.jsonl`'s `task_completed` events (T01, T02 and T03; T04 is a human unit
and records none).

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 5.50 | 0.83 | 1 |
| T02 | 5.50 | 0.71 | 1 |
| T03 | 3.50 | 0.38 | 1 |
| T04 (human) | 0.00 | 0.00 | 0 |
| G1-CLOSE, this run | 5.00 | not yet recorded | 1 |
| **Total** | **19.50** | **1.92 before this run** | |

The unit plans add up to 19.50 against `planned_cost_usd: 20.00` in `PLAN.md` (0.50 of unallocated margin);
the gate budget in `GATE-01.md` is 25.00. Spend before this run is 1.92, 10% of the plan and 8% of the gate
budget. This run's cost is not in `events.jsonl` at the time of writing (its `agent_session_started` is the
last event); even if it cost the full 5.00 for the close unit, the feature reaches 6.92, under both figures.
Nothing went over plan: every implementation unit passed on its first attempt, and no unit was re-armed. T01
reported that it had already written most of the adapter's comparison rules, so T02 added tests and the
two filters it named, which is why T02 cost 0.71 of 5.50. The off-plan signals are not cost: the driver
recorded two `driver_staleness_detected` events (`lint_monitoring.py` changed under a pinned build; neither
halted), and one `human_escalation` at T04 as designed.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| driver build staleness | 2 | After T01 and after T03 the driver reported `driver_restart_required` because `specfuse/loop/lint_monitoring.py` changed while a build was pinned; `halted` was false both times and the build was re-pinned before the close (`driver_build_pinned` at 17:13:48 UTC) |
| human step | 1 | T04 halted the driver for the live parse, by design (`human_escalation`, reason `human_step_required`); the operator ran the live class and recorded `live-run.txt` |
| probe artifact in this close | 1 | The first mutation probe used a scratch copy missing two files, so its baseline failed and its results were discarded; the second run used a corrected scratch copy |
