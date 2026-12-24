<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0260, cap new monitor issues per component and roll the overflow up

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the six clauses has a test class that asserts it,
all 23 tests in the feature's three modules and the neighbouring `test_monitor_one_issue_per_fingerprint`
pass, and no `unittest.skip` survives. Reading the code against each clause found nothing that
contradicts one. Probes found four proof gaps and one wording mismatch, and the size of a summary
for a flood past about 300 fingerprints turned out to be a real limit that no clause or test
covers; all five are in `FOLLOW-UPS.md`, none changes a clause's outcome under `GATE-01.md`.

## Measurements

Run in this close, fresh, unless a line says otherwise. The probe script and the mutated copy of
the tree lived under `$TMPDIR` and were deleted; no source or test file in the checkout was edited.
No git command changed anything; a few read-only ones (`status`, `diff --stat`, `log`, `show --stat`)
ran before the no-git rule was applied, and the head commit `b5f6b268` was read from `.git/`.

carried forward: 0 criteria, re-measured: 13

All 13 criteria were re-measured in this attempt (the worklist carried none forward). The three
"red, then green" criteria (T01#1, T02#1, T03#1) were re-measured only for their passing half; that
the tests failed before the change was not re-run, and they stay `unverified` in
`GATE-01-CRITERIA.md`. The other ten are recorded `pass`, `narrow`, against `b5f6b268`.

### feature_oracle: PASS

`python3 -m unittest tests.test_monitor_issue_cap -v -b`: exit 0, `Ran 7 tests`, `OK`, no skips.
That module covers clauses 1 and 2; clauses 3 to 6 are covered by the two other modules below.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_monitor_issue_cap tests.test_monitor_issue_cap_summary tests.test_monitor_issue_cap_config tests.test_monitor_one_issue_per_fingerprint -v -b` | exit 0, `Ran 23 tests`, `OK` |
| `grep -nE "skip"` over `tests/test_monitor_issue_cap*.py` | exit 1, no match: no `unittest.skip`, `skipIf`, `skipUnless` or `skipTest` survives |
| `diff .specfuse/monitoring.yml.example specfuse/loop/data/monitoring.yml.example` | exit 0, identical; `scripts/sync-scaffold.sh` line 321 lists the file |
| `diff docs/concepts/monitoring-schema.md specfuse/loop/data/docs/concepts/monitoring-schema.md` | exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0 |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 (after adding the four entries below) |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-24 13:50:49 UTC (`GATE-01.md` `broad_run`,
`events.jsonl` index 190) reports `ok: true` with no failing gate.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, the cap holds | `CapHoldsTest` (`tests/test_monitor_issue_cap.py`): 25 fingerprints give 10 finding creates and one summary create; `issue_cap: 3` gives 3 and a title naming 22; two components get 10 each; ten existing issues are updated and not counted | yes; the table's first-seen cell is not asserted (follow-up) |
| 2, reported, non-zero, watermark advances | `ReportedAndNonZeroTest` (`tests/test_monitor_issue_cap.py`): regex `created 10, updated 0, throttled 0, rolled up 15 \(summary #\d+\)`, exit 1, `production.json` rewritten to `_NOW`; a 10-finding run prints no `rolled up` and exits 0 | yes |
| 3, one summary per component, updated | `SummaryUpdatedTest` (`tests/test_monitor_issue_cap_summary.py`): the second run makes one edit to the open summary, no create, `\| 2 \|` and the later time in the body, exit 0, `rolled up 15` printed | yes; a held entry's own last-seen cell is not asserted (follow-up) |
| 4, held while open, released when closed | `HeldWhileOpenTest`, `ReleasedWhenClosedTest`, `OwnIssueWinsTest` (`tests/test_monitor_issue_cap_summary.py`) | yes; a closed summary is modelled as an empty listing, not a `CLOSED` row (follow-up); "closed inside the lookup window" is covered for open issues only |
| 5, summary errors hold the watermark | `SummaryErrorHoldsWatermarkTest` (`tests/test_monitor_issue_cap_summary.py`): a failing list, create and edit each give exit 1, `web-api: summary issue errored`, the marker file unchanged; on a create failure the other component still files | yes |
| 6, configured, linted, documented | `IssueCapLintTest`, `DryRunReportsCapTest`, `DocumentedTest` (`tests/test_monitor_issue_cap_config.py`) | yes; `ERROR:` wording and a dry run with a configured cap are not asserted (follow-ups) |

Clause 6, read in the code: `lint_monitoring._check_components` appends one finding per bad value
(`0`, `-1`, `True`, `2.5`, `"10"` each tested, one finding apiece), and `specfuse monitor run`
validates the file before running, so a bad cap stops the run. The finding reads
`component 'web': 'issue_cap' must be an integer >= 1, got 0` and is printed as `FAIL — 1
finding(s):` with exit 1; the linter has no `ERROR:` prefix for any key. The dry run prints
`would create C, would roll up R` only for a component over its cap, and does not read the open
summary or existing issues (no `gh` call, as the clause says).

Clauses read in the code: order per finding in `cli.py` is own-issue first (`record_finding` with
`allow_create=False` still looks the fingerprint up), then held in the open summary, then under the
cap, then a new summary entry; the summary is written once per component per environment after its
findings; exit 1 is set by `any_rolled_up`, which only a fingerprint new to the summary sets.
Nothing in this reading contradicts a clause.

### Mutation probe

One text substitution each in a scratch copy of `specfuse/`, `tests/`, `docs/` and the example file,
then the three `tests.test_monitor_issue_cap*` modules with `PYTHONDONTWRITEBYTECODE=1`. A first
pass that left bytecode caches in place reported two substitutions as surviving that a clean pass
caught; the table is the clean pass. "Caught" means `FAILED`.

| Substitution | Result |
|---|---|
| default cap 10 changed to 11 | caught |
| cap check `>=` to `>` | caught |
| cap never reached | caught |
| held fingerprint allowed to file its own issue | caught |
| held-only run exits 1 | caught |
| overflow no longer sets exit 1 | caught |
| summary create or edit error does not hold the watermark | caught |
| summary listing error does not hold the watermark | caught |
| `rolled up` reworded | caught |
| summary label dropped on create | caught |
| edit replaces the occurrence count instead of adding | caught |
| `record_finding` skips the issue lookup when creation is not allowed | caught |
| lint accepts `0` | caught |
| lint accepts a boolean | caught |
| lint accepts a float | caught |
| live run ignores a configured cap | caught |
| dry-run wording `would roll up` changed | caught |
| `find_rollup_issue` returns a closed summary | survives, `OK`; code correct, proof gap (follow-up) |
| a held entry's `last_seen` not moved on edit | survives, `OK`; proof gap (follow-up) |
| table row's first-seen cell emptied | survives, `OK`; proof gap (follow-up) |
| dry run ignores a configured cap | survives, `OK`; proof gap (follow-up) |

Not a probe, a measurement: `_render_rollup_body` with 300 entries (sha256 fingerprints, 60-character
titles) gives a 64,499-character body; with 400 it raises `RuntimeError` (73,368-character meta
against GitHub's 65,536). See the first follow-up.

## What the loop did NOT verify

- A real `gh` against GitHub. Every test uses a recording stub runner; none runs `gh`. The broad
  run already found one defect the stub could not see: `ROLLUP_LABEL` had no `LABEL_REGISTRY`
  entry, which makes a real `gh issue create` reject the label (fixed in `04b8f867`). The real
  shapes of `gh issue list --label monitoring-finding-rollup`, of `gh issue create` for the summary
  and of `gh issue edit --body` were not observed, nor was GitHub's secondary rate limit under a
  real flood.
- The summary body's size for a flood of several hundred fingerprints against GitHub's body limit.
  No test rolls up more than 25 fingerprints. The scratch measurement above shows the render
  failing between 300 and 400 entries, which is where #3592's flood (336 for one component) sits;
  the real limit also depends on title length and GitHub's own counting. It is a follow-up.
- The post-merge check in `PLAN.md`: on a consumer with a component that produces more than 10 new
  fingerprints in one window, one `specfuse monitor run` creates 10 issues and one
  `monitoring-finding-rollup` issue, prints `rolled up N`, exits 1, and the next run updates that
  summary instead of opening another. It cannot be observed before merge.
- That a scheduled consumer treats the new exit 1 as intended. A schedule that alerts on a non-zero
  exit will now alert on an overflow run; nothing was run against a real schedule.
- Two environments in one run sharing a component's cap and summary: the code keeps a per-run
  `created_by_component` and a per-run summary cache, but every test uses one environment.
- That the "red" half of each "red, then green" criterion held (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All changed or added; one changelog entry each in `changelog.d/`, tracing to
`FEAT-LOOP-2026-0260` and citing #3593.

1. A run creates at most 10 new issues per component by default; the rest are rolled up (changed).
2. The `monitoring-finding-rollup` summary issue per component and its hold-until-closed rule
   (added).
3. The `rolled up N (summary #M)` text on the component's line and exit code 1 on a run that newly
   rolled up a fingerprint (changed).
4. The `components[].issue_cap` key, its lint rule, its dry-run line and its documentation (added).

**Upgrade effect to read before release.** Item 1 changes the default for every consumer: a run that
today files more than 10 new issues for one component will file 10 and a summary, and item 3 makes
that run exit 1. A schedule that alerts on a non-zero exit will alert on the first overflow.
`PLAN.md` decision 6 chose this.

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` from `events.jsonl` (three events, one per implementation
unit) and the units' frontmatter `cost_usd`, which agree.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 6.00 | 0.36 | 1 |
| T02 | 6.00 | 0.51 | 1 |
| T03 | 4.00 | 0.23 | 1 |
| G1-CLOSE | 5.00 | not yet recorded | 1 (this one) |
| **Total** | **21.00** | **1.10 before this close** | |

The unit plans add up to 21.00, matching `planned_cost_usd` in `PLAN.md`. The implementation units
used 1.10 of 16.00 planned. This close's own cost is not in `events.jsonl` at the time of writing, so
the total after it is unknown; even at its full 5.00 the feature stays under the gate budget of
26.00. The driver's budget projection (`events.jsonl` index 152) read $6.10 against a $42.00 cap.
The one off-plan event was not a unit's cost: the first broad run failed after all three units
passed (see below), and its fix was made outside any unit, in commit `04b8f867`.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` and `coverage` | 1 | 13:32 UTC run: `tests` failed (`failures=3`), `coverage` failed with `no_gate_marker`; `human_escalation` `broad_run_gate_failure`, no unit's attempt count charged. Fixed in `04b8f867` (`ROLLUP_LABEL` unregistered in `LABEL_REGISTRY`; packaged `monitoring-schema.md` copy behind the canonical one); the 13:50 run was `ok` with no failing gate |

The narrow tier could not see either defect: both live outside the files the units' tests cover,
which is what the once-per-gate broad run is for. One `driver_staleness_detected` notice
(`driver_restart_required`, after T03 touched `lint_monitoring.py`) did not halt the run.
