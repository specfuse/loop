<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0260, cap new monitor issues per component and roll the overflow up

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the seven clauses has a test class that asserts it,
all 27 tests in the feature's four modules and the neighbouring `test_monitor_one_issue_per_fingerprint`
pass, and no `unittest.skip` survives. Reading the code against each clause found nothing that
contradicts one. Clause 7 (summary pages, added with T04) holds: 410 fingerprints give 10 finding
issues and two summary pages of 64,580 and 42,229 characters, each of the 400 overflow fingerprints on
exactly one page. #3827, the limit the first close found, is discharged by it. Probes found five proof
gaps and one wording mismatch, all in `FOLLOW-UPS.md`; none changes a clause's outcome under
`GATE-01.md`.

## Measurements

Run in this close, fresh. The probe script and the scratch copy of the tree lived under `$TMPDIR`
and were not committed; no source or test file in the checkout was edited. No git command changed
anything; the earlier read-only ones (`diff`, `log`, `show`) only read history.

carried forward: 0 criteria, re-measured: 14

The worklist carried nothing forward: ten criteria were invalidated by the T04 change to
`specfuse/monitor/cli.py` and were re-measured, and the four T04 criteria (#2 to #5) were measured
for the first time. All 14 are recorded `pass`, `narrow`, against `cef2f3c8` in `GATE-01-CRITERIA.md`.
The four "red, then green" criteria (T01#1, T02#1, T03#1, T04#1) were re-measured only for their
passing half; that the tests failed before the change was not re-run, and they stay `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_monitor_issue_cap -v -b`: exit 0, `Ran 7 tests`, `OK`, no skips.
That module covers clauses 1 and 2; clauses 3 to 7 are covered by the three other modules below.
This oracle does not reach clause 7, so the pages module was also run on its own (next table).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_monitor_issue_cap tests.test_monitor_issue_cap_summary tests.test_monitor_issue_cap_config tests.test_monitor_issue_cap_pages tests.test_monitor_one_issue_per_fingerprint -v -b` | exit 0, `Ran 27 tests`, `OK` |
| `python3 -m unittest tests.test_monitor_issue_cap_summary -b`, `..._config -b`, `..._pages -b` | each `OK` |
| `grep -nE "skip" tests/test_monitor_issue_cap*.py` | exit 1, no match: no `unittest.skip`, `skipIf`, `skipUnless` or `skipTest` survives |
| `diff .specfuse/monitoring.yml.example specfuse/loop/data/monitoring.yml.example` | exit 0, identical |
| `diff docs/concepts/monitoring-schema.md specfuse/loop/data/docs/concepts/monitoring-schema.md` | exit 0, identical; the text says the summary continues on "further pages" |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0 |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0, after the two edits below |
| `python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0260/G1-CLOSE` | exit 0, prints no test selection (a close has none) |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-24 17:06:49 UTC (`GATE-01.md` `broad_run`,
`events.jsonl` index 294) reports `ok: true` with no failing gate.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, the cap holds | `CapHoldsTest` (`tests/test_monitor_issue_cap.py`): 25 fingerprints give 10 finding creates and one summary create; `issue_cap: 3` gives 3 and a title naming 22; two components get 10 each; ten existing issues are updated and not counted | yes; the table's first-seen cell is not asserted (#3829) |
| 2, reported, non-zero, watermark advances | `ReportedAndNonZeroTest` (`tests/test_monitor_issue_cap.py`): regex `created 10, updated 0, throttled 0, rolled up 15 \(summary #\d+\)`, exit 1, `production.json` rewritten to `_NOW`; a 10-finding run prints no `rolled up` and exits 0 | yes |
| 3, one summary per component, updated | `SummaryUpdatedTest` (`tests/test_monitor_issue_cap_summary.py`): the second run makes one edit to the open summary, no create, `\| 2 \|` and the later time in the body, exit 0 | yes; a held entry's own last-seen cell is not asserted (#3829) |
| 4, held while open, released when closed | `HeldWhileOpenTest`, `ReleasedWhenClosedTest`, `OwnIssueWinsTest` (`tests/test_monitor_issue_cap_summary.py`) | yes; a closed summary is modelled as an empty listing, not a `CLOSED` row (#3828) |
| 5, summary errors hold the watermark | `SummaryErrorHoldsWatermarkTest` (`tests/test_monitor_issue_cap_summary.py`): a failing list, create and edit each give exit 1, `web-api: summary issue errored`, the marker file unchanged; on a create failure the other component still files | yes |
| 6, configured, linted, documented | `IssueCapLintTest`, `DryRunReportsCapTest`, `DocumentedTest` (`tests/test_monitor_issue_cap_config.py`) | yes; `ERROR:` wording (#3831) and a dry run with a configured cap (#3830) are not asserted |
| 7, a large overflow fits on pages | `LargeOverflowFitsTest`, `PagesUpdatedTest`, `ClosedPageReleasesOnlyItsOwnTest` (`tests/test_monitor_issue_cap_pages.py`) | yes; the 65,536 bound in the test is the code's own constant (follow-up) |

Clause 7, measured with the test's fixture (410 fingerprints, 90-character titles): 10 finding creates,
2 summary creates, page bodies 64,580 and 42,229 characters, 302 and 98 fingerprints held, exit 1, the
line `rolled up 400 (summary #111, #112)`, the watermark rewritten.

Clause 6, read in the code (unchanged since the first close): `lint_monitoring._check_components`
appends one finding per bad value and prints it as `FAIL - 1 finding(s):` with exit 1; the linter has
no `ERROR:` prefix for any key. The dry run prints `would create C, would roll up R` only for a
component over its cap and makes no `gh` call.

Clauses read in the code: order per finding in `cli.py` is own-issue first, then held in any open page
(`held` is the union over the pages), then under the cap, then a new summary entry; the summary is
written once per component per environment after its findings; exit 1 is set by `any_rolled_up`,
which only a fingerprint new to every page sets. `record_rollup` places a held fingerprint on the page
that holds it, fills the last page while the head stays under `ROLLUP_BODY_LIMIT - 1000`, then opens
a page, and writes only the pages it touched. Nothing in this reading contradicts a clause.

### Mutation probe

One text substitution each in a scratch copy of `specfuse/`, `tests/`, `docs/` and the example file,
then the four `tests.test_monitor_issue_cap*` modules with `PYTHONDONTWRITEBYTECODE=1`. "Caught" means
the run exited non-zero. The first group is the clause 7 / pages code, probed new this close; the second
repeats the earlier close's probes that touch code T04 changed.

| Substitution | Result |
|---|---|
| page fit check always true (no margin) | caught |
| a held fingerprint re-added to the last page instead of its own | caught |
| every page edited, not only touched ones | caught |
| only the first open page read back | caught |
| a full page never continues on a new page | caught |
| page header `(page N)` dropped | caught |
| summary line names only the first page written | caught |
| default cap 10 changed to 11 | caught |
| cap check `>=` to `>` | caught |
| overflow no longer sets exit 1 | caught |
| `rolled up` reworded | caught |
| body limit constant `65536` changed to `70000` | survives, `OK`; the test compares to the imported constant; proof gap (follow-up) |
| created page's title loses `(page N)` | survives, `OK`; proof gap (follow-up) |
| `find_rollup_issue` returns a closed summary | survives, `OK`; proof gap, #3828 |
| a held entry's `last_seen` not moved on edit | survives, `OK`; proof gap, #3829 |
| table row's first-seen cell emptied | survives, `OK`; proof gap, #3829 |
| dry run ignores a configured cap | survives, `OK`; proof gap, #3830 |

The earlier close's other substitutions (lint accepting `0`, a boolean or a float, a live run ignoring
a configured cap, the label dropped, the occurrence count replaced, a summary error not holding the
watermark, `record_finding` skipping the lookup) were not repeated: the code they touch is unchanged
since, and the tests still pass unedited.

## What the loop did NOT verify

- A real `gh` against GitHub. Every test uses a recording stub runner; none runs `gh`. The first broad
  run already found one defect the stub could not see: `ROLLUP_LABEL` had no `LABEL_REGISTRY` entry,
  which makes a real `gh issue create` reject the label (fixed in `04b8f867`). The real shapes of
  `gh issue list --label monitoring-finding-rollup`, of `gh issue create` for a summary page and of
  `gh issue edit --body` were not observed, nor was GitHub's secondary rate limit under a real flood,
  nor several pages created in quick succession.
- GitHub's own acceptance of a summary page near the body limit. The tests measure the body's
  length in characters against 65,536 and never send one; GitHub may count differently (bytes, or after
  its own normalising), and the largest measured page is 64,580 characters, 956 under the bound.
- The post-merge check in `PLAN.md`: on a consumer with a component that produces more than 10 new
  fingerprints in one window, one `specfuse monitor run` creates 10 issues and one
  `monitoring-finding-rollup` issue, prints `rolled up N`, exits 1, and the next run updates that
  summary instead of opening another. It cannot be observed before merge.
- That a scheduled consumer treats the new exit 1 as intended. A schedule that alerts on a non-zero
  exit will now alert on an overflow run; nothing was run against a real schedule.
- Two environments in one run sharing a component's cap and its pages: the code keeps a per-run
  `created_by_component` and a per-run page cache, but every test uses one environment.
- Page titles and numbers after a middle page is closed. Read in the code only: a page is numbered by its
  place among the open pages, so after page 1 closes the old page 2 is rewritten as `(page 1)` in its
  body while its title still says page 2. Cosmetic; in the follow-up on page labels.
- That the "red" half of each "red, then green" criterion held (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All changed or added; one changelog entry each in `changelog.d/`, tracing to
`FEAT-LOOP-2026-0260`. The first entry says plainly that a run now creates at most 10 new issues per
component by default.

1. A run creates at most 10 new issues per component by default; the rest are rolled up (changed;
   #3593).
2. The `monitoring-finding-rollup` summary issue per component, its further pages once one body is
   full, and its hold-until-closed rule (added; #3593 and #3827; entry edited this close to describe the
   pages).
3. The `rolled up N (summary #M)` text on the component's line, now listing every page written, and
   exit code 1 on a run that newly rolled up a fingerprint (changed; #3593; entry edited this close
   for the page list).
4. The `components[].issue_cap` key, its lint rule, its dry-run line and its documentation (added;
   #3593).

**Upgrade effect to read before release.** Item 1 changes the default for every consumer: a run that
today files more than 10 new issues for one component will file 10 and a summary, and item 3 makes
that run exit 1. A schedule that alerts on a non-zero exit will alert on the first overflow.
`PLAN.md` decision 6 chose this; decision 11 added the pages.

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` from `events.jsonl` (events 31, 63, 95, 256 for T01 to T04 and
220 for the first close) and the units' frontmatter `cost_usd`, which agree.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 6.00 | 0.36 | 1 |
| T02 | 6.00 | 0.51 | 1 |
| T03 | 4.00 | 0.23 | 1 |
| T04 | 4.00 | 0.63 | 1 |
| G1-CLOSE, first run | 5.00 | 1.32 | 1 |
| G1-CLOSE, this re-run | (same unit) | not yet recorded | 1 (this one) |
| **Total** | **25.00** | **3.04 before this re-run** | |

The unit plans add up to 25.00, matching `planned_cost_usd` in `PLAN.md`; the gate budget is 26.00.
Spend so far is 3.04, 12% of the plan. The re-run's own cost is not in `events.jsonl` at the time of
writing, so the total after it is unknown; even at the close's full 5.00 again the feature stays
under both figures. The only off-plan spend is the re-arm itself: T04 and the second close
(4.00 planned for T04) were added after the first close found #3827, and `PLAN.md` decision 11
records the operator choosing them. The first broad run failed once, after T03 (`events.jsonl` index
151), and was fixed outside any unit in `04b8f867`; the two later broad runs (13:50 and 17:06) were `ok`.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` and `coverage` | 1 | 13:32 UTC run: `tests` failed (`failures=3`), `coverage` failed with `no_gate_marker`; `human_escalation` `broad_run_gate_failure`, no unit's attempt count charged. Fixed in `04b8f867` (`ROLLUP_LABEL` unregistered in `LABEL_REGISTRY`; packaged `monitoring-schema.md` copy behind the canonical one) |
| design limit found by the first close | 1 | a summary of several hundred fingerprints cannot fit one issue body (#3827); no unit failed, the clauses held, and the first close filed it as a follow-up; the operator re-armed the gate for T04 |

The narrow tier could not see the first class's defects: both live outside the files the units' tests
cover, which is what the once-per-gate broad run is for. The second class is a gap in the clauses
themselves, not in a unit: no clause named the body limit until clause 7 did. The driver's staleness
notice (`driver_restart_required`, after T03 touched `lint_monitoring.py`) did not halt the run.
