<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0260, cap new monitor issues per component and roll the overflow up

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the seven clauses has a test class that asserts it,
all 29 tests in the feature's four modules and the neighbouring `test_monitor_one_issue_per_fingerprint`
pass, and no `unittest.skip` survives. Production code (`specfuse/`, `docs/`, the example file) is
byte-identical to the tree of the second and third closes; the only changes since the second close are the
two test edits (`IssueCapLintCliTest` added, the pages test asserting the literal 65536) and two reworded
changelog fragments. Reading the code against each clause found nothing that contradicts one. The second
close was lowered to `not_met` because clause 6 promised an `ERROR:` the linter never prints; clause 6 now
states the linter's real output (`FAIL` header, one finding, exit 1) and a test runs the linter to check
it. The third close measured `met` and the judge agreed, but a stale `verdict: not_met` left in this unit's
frontmatter by the second re-arm stood; this close was armed without it. Clause 7 (summary pages) holds, and
#3827 stays discharged by it. Four proof gaps remain open in `FOLLOW-UPS.md` (#3828, #3829, #3830, #3833);
none changes a clause's outcome under `GATE-01.md`.

## Measurements

Run in this close (fourth), fresh, at `96d6af53`. The probe scratch copy lived under `$TMPDIR` and was not
committed; no source or test file in the checkout was edited. No git command changed anything.

carried forward: 6 criteria, re-measured: 12

The six carried criteria are T01#2, T01#3 and T02#2 to T02#5, proved on attempt 1 and not invalidated
(none of their covered paths changed). The twelve re-measured are T03#2 to T03#5 (the config test file
changed) and T04#2 to T04#5 (the pages test file changed), all eight recorded `pass`, `narrow`, against
`96d6af53` in `GATE-01-CRITERIA.md` (T03#5 and T04#5 by `diff` of the canonical and packaged copies, the
others by their module), plus the four "red, then green" criteria (T01#1, T02#1, T03#1, T04#1).
Those four were re-examined and cannot be re-measured: the test files they name now exist and pass, and
that they failed before the change cannot be reproduced without reverting the production code, which this
close may not touch. They stay `unverified` and are listed under what the loop did not verify. The close's own feature-level question was
re-run in full below, regardless of the carried criteria.

### feature_oracle: PASS

`python3 -m unittest tests.test_monitor_issue_cap -v -b`: exit 0, `Ran 7 tests`, `OK`, no skips.
That module covers clauses 1 and 2; clauses 3 to 7 are covered by the three other modules below.
This oracle does not reach clauses 3 to 7, so each other module was also run on its own.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_monitor_issue_cap tests.test_monitor_issue_cap_summary tests.test_monitor_issue_cap_config tests.test_monitor_issue_cap_pages tests.test_monitor_one_issue_per_fingerprint -b` | exit 0, `Ran 29 tests`, `OK` |
| `python3 -m unittest tests.test_monitor_issue_cap_summary -b`, `..._config -b`, `..._pages -b` | each exit 0, `OK` (8, 7 and 4 tests) |
| `grep -nE "skip" tests/test_monitor_issue_cap*.py` | exit 1, no match: no `unittest.skip`, `skipIf`, `skipUnless` or `skipTest` survives |
| `diff .specfuse/monitoring.yml.example specfuse/loop/data/monitoring.yml.example` | exit 0, identical |
| `diff docs/concepts/monitoring-schema.md specfuse/loop/data/docs/concepts/monitoring-schema.md` | exit 0, identical; the text says the summary continues on "further pages" |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0 |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0; the four `FEAT-LOOP-2026-0260-*.md` fragments in `changelog.d/` read, one per consumer-visible change |
| the linter's `main()` on the `IssueCapLintCliTest` fixture with `issue_cap: 0` | exit 1; output `FAIL — 1 finding(s):` then `  - component 'web': 'issue_cap' must be an integer >= 1, got 0` |
| the same with `issue_cap: 5` | exit 0; `OK — monitoring config is structurally valid (or absent).` |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-24 17:30:44 UTC (`GATE-01.md` `broad_run`, `events.jsonl`
index 367) reports `ok: true` with no failing gate.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, the cap holds | `CapHoldsTest` (`tests/test_monitor_issue_cap.py`): 25 fingerprints give 10 finding creates and one summary create; `issue_cap: 3` gives 3 and a title naming 22; two components get 10 each; ten existing issues are updated and not counted | yes; the table's first-seen cell is not asserted (#3829) |
| 2, reported, non-zero, watermark advances | `ReportedAndNonZeroTest` (`tests/test_monitor_issue_cap.py`): regex `created 10, updated 0, throttled 0, rolled up 15 \(summary #\d+\)`, exit 1, `production.json` rewritten to `_NOW`; a 10-finding run prints no `rolled up` and exits 0 | yes |
| 3, one summary per component, updated | `SummaryUpdatedTest` (`tests/test_monitor_issue_cap_summary.py`): the second run makes one edit to the open summary, no create, `\| 2 \|` and the later time in the body, exit 0 | yes; a held entry's own last-seen cell is not asserted (#3829) |
| 4, held while open, released when closed | `HeldWhileOpenTest`, `ReleasedWhenClosedTest`, `OwnIssueWinsTest` (`tests/test_monitor_issue_cap_summary.py`) | yes; a closed summary is modelled as an empty listing, not a `CLOSED` row (#3828) |
| 5, summary errors hold the watermark | `SummaryErrorHoldsWatermarkTest` (`tests/test_monitor_issue_cap_summary.py`): a failing list, create and edit each give exit 1, `web-api: summary issue errored`, the marker file unchanged; on a create failure the other component still files | yes |
| 6, configured, linted, documented | `IssueCapLintTest` (the finding), `IssueCapLintCliTest` (the `FAIL` header, exit 1, one finding naming `web` and `issue_cap`; exit 0 for a valid cap), `DryRunReportsCapTest`, `DocumentedTest` (`tests/test_monitor_issue_cap_config.py`) | yes; a dry run with a configured cap is not asserted (#3830) |
| 7, a large overflow fits on pages | `LargeOverflowFitsTest`, `PagesUpdatedTest`, `ClosedPageReleasesOnlyItsOwnTest` (`tests/test_monitor_issue_cap_pages.py`); the 65,536 bound is the literal | yes; page titles are not asserted (#3833) |

Clause 7, measured with the test's fixture in the second close (the pages code is unchanged): 410
fingerprints, 10 finding creates, 2 summary creates, page bodies 64,580 and 42,229 characters, 302 and 98
fingerprints held, exit 1, the line `rolled up 400 (summary #111, #112)`, the watermark rewritten.

Clauses read in the code, which `git diff cef2f3c8 HEAD -- specfuse docs .specfuse/monitoring.yml.example`
shows unchanged: order per finding in `cli.py` is own-issue first, then held in any open page, then under
the cap, then a new summary entry; the summary is written once per component per environment after its
findings; exit 1 is set by `any_rolled_up`, which only a fingerprint new to every page sets. The dry run
prints `would create C, would roll up R` only for a component over its cap and makes no `gh` call.
Nothing in this reading contradicts a clause.

### Mutation probe

One text substitution each in a scratch copy of `specfuse/`, `tests/`, `docs/` and the example file, then
the four `tests.test_monitor_issue_cap*` modules with `PYTHONDONTWRITEBYTECODE=1`. "Caught" means the run
exited non-zero. The unmodified scratch copy exited 0 before the probes and after them.

| Substitution | Result in this close |
|---|---|
| `ROLLUP_BODY_LIMIT = 65536` changed to `70000` | caught, exit 1 |
| `DEFAULT_ISSUE_CAP` 10 changed to 11 | caught, exit 1 |
| overflow no longer sets exit 1 (`any_rolled_up` dropped from the return) | caught, exit 1 |
| lint accepts `0` (`issue_cap < 1` to `< 0`) | caught, exit 1 |
| `find_rollup_issue`'s `state == "OPEN"` filter removed | survived, exit 0 (#3828, known) |

The third close's other substitutions (lint accepts a boolean, finding drops the key or the component name,
`FAIL` header changed, lint returns 0 with findings) and the second close's (page fit check, held
fingerprint placement, pages edited only when touched, first page only read back, no continuation page,
page header, summary line naming one page, cap check `>=` to `>`, `rolled up` reworded, label dropped,
occurrence count replaced, a summary error not holding the watermark, `record_finding` skipping the
lookup) were not repeated: `git diff cef2f3c8 HEAD -- specfuse docs .specfuse/monitoring.yml.example` is
empty, and the tests they hit are unedited since the third close. The five proof gaps that survived
before survive now, because no test that bears on them was added: `find_rollup_issue` returning a closed
summary (#3828, re-run this close), a held entry's `last_seen` not moving and the first-seen cell emptied
(#3829), a dry run ignoring a configured cap (#3830), a created page's title losing `(page N)` (#3833).
Only #3828 was re-run.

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
- Four of the five surviving proof-gap probes in this close (#3829, #3830, #3833; see Mutation probe): their state rests on the second close.

## Consumer-visible contract changes

All changed or added; one changelog entry each in `changelog.d/`, tracing to `FEAT-LOOP-2026-0260`
(four fragments, no duplicates; `python3 -m specfuse.loop.changelog_fragments check` exits 0). The first
entry says plainly that a run now creates at most 10 new issues per component by default. No fragment
needed an edit in this close: the clause 6 reword changed no consumer-visible behaviour, and each fragment
still matches the code (default 10, the summary and its pages, `rolled up` text and exit 1, `issue_cap`).

1. A run creates at most 10 new issues per component by default; the rest are rolled up (changed;
   #3593).
2. The `monitoring-finding-rollup` summary issue per component, its further pages once one body is
   full, and its hold-until-closed rule (added; #3593 and #3827).
3. The `rolled up N (summary #M)` text on the component's line, listing every page written, and exit
   code 1 on a run that newly rolled up a fingerprint (changed; #3593).
4. The `components[].issue_cap` key, its lint rule, its dry-run line and its documentation (added;
   #3593).

**Upgrade effect to read before release.** Item 1 changes the default for every consumer: a run that
today files more than 10 new issues for one component will file 10 and a summary, and item 3 makes
that run exit 1. A schedule that alerts on a non-zero exit will alert on the first overflow.
`PLAN.md` decision 6 chose this; decision 11 added the pages.

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are the `cost_usd` in `events.jsonl`'s `task_completed` `attempts_usage` (events 32, 64, 96, 257
for T01 to T04; 221, 326 and 399 for the first three closes) and the units' frontmatter `cost_usd` and
`re_arm_history[].prior_cost_usd`, which agree (`cumulative_cost_usd` 3.349189 for the three closes).

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 6.00 | 0.36 | 1 |
| T02 | 6.00 | 0.51 | 1 |
| T03 | 4.00 | 0.23 | 1 |
| T04 | 4.00 | 0.63 | 1 |
| G1-CLOSE, first run | 5.00 | 1.32 | 1 |
| G1-CLOSE, second run | (same unit) | 1.07 | 1 |
| G1-CLOSE, third run | (same unit) | 0.97 | 1 |
| G1-CLOSE, this fourth run | (same unit) | not yet recorded | 1 (this one) |
| **Total** | **25.00** | **5.08 before this run** | |

The unit plans add up to 25.00, matching `planned_cost_usd` in `PLAN.md`; the gate budget is 26.00.
Spend so far is 5.08 (1.73 for the four units plus 3.35 for three closes), 20% of the plan. This run's own
cost is not in `events.jsonl` at the time of writing; even at the close's full 5.00 the feature would reach
10.08, under both figures. The off-plan spend is the three re-arms of the close: the first for T04 and the
pages (#3827, `PLAN.md` decision 11), the second because the judge lowered the second close on clause 6's
`ERROR:` wording (#3831, #3834), which cost one more close run (1.07) and a test-only change outside any
unit, the third because a stale `not_met` verdict in the unit's frontmatter overrode a `met` measurement and
a `met` judge (0.97 for the third run, 1.0 expected for this one). The broad runs: 13:32 failed once
(below), 13:50 `ok`, 17:06 `ok`, 17:30 `ok` (events 132, 190, 294, 367).

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` and `coverage` | 1 | 13:32 UTC run: `tests` failed (`failures=3`), `coverage` failed with `no_gate_marker`; `human_escalation` `broad_run_gate_failure`, no unit's attempt count charged. Fixed in `04b8f867` (`ROLLUP_LABEL` unregistered in `LABEL_REGISTRY`; packaged `monitoring-schema.md` copy behind the canonical one) |
| design limit found by the first close | 1 | a summary of several hundred fingerprints cannot fit one issue body (#3827); no unit failed, the clauses held, and the first close filed it as a follow-up; the operator re-armed the gate for T04 |
| clause wording contradicted by the code's real output | 1 | clause 6 said the linter reports an `ERROR:`; it prints a `FAIL` header (#3831, #3834). The second close read it and recorded it as a wording follow-up; the judge lowered the verdict because a clause the code contradicts is `not_met`. Fixed by rewording the clause and adding `IssueCapLintCliTest`, no production change |

The narrow tier could not see the first class's defects: both live outside the files the units' tests
cover, which is what the once-per-gate broad run is for. The second class is a gap in the clauses
themselves, not in a unit: no clause named the body limit until clause 7 did. The third is the same kind of
gap in a clause's drafting: the clause named a token nobody had checked against the linter's output, and no
test ran the linter, so the unit tests passed over it until a close read the clause literally.

A fourth class is bookkeeping, not code or clauses: the second re-arm left the judge-lowered `verdict: not_met`
in the close's frontmatter, so the third close's `met` was recorded as `not_met` even though the judge
agreed (`judged` event 397: `close_verdict` `not_met`, `judge_verdict` `met`). No test or probe could have
seen it; the fix was to re-arm without the stale value. It cost one close run.
