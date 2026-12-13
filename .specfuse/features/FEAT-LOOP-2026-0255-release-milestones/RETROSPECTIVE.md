<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). The fourth close's rows that broke clause wording are now caught, all 126
tests of the gate's oracle pass, and no test is skipped. `GATE-01.md` also says every clause is
proven by a test class. New substitutions, in places no earlier table tried, still break wording in
clauses 1, 3, 4 and 6 with no test failing. Clauses 2 and 5 held. On every one of these points the
unmodified code behaves as the clause says, so these are proof gaps. One separate point is a
difference between code and wording: `feature_tracking` leaves an existing, different
`github_issue:` in `PLAN.md` (clause 6, last row of `FOLLOW-UPS.md`).

## Measurements

All lines below were run in this close (the fifth of the gate) unless marked otherwise. No git
command was typed; the tests and probes run git themselves. Probe scripts and mutated copies lived
under `$TMPDIR`. No source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 52

That line is the driver's accounting. In substance, the "passes" half of the unit criteria was
re-run through the oracles below. The "fails before" halves were re-run only as far as the
mutation rows below repeat them.

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 126 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency tests.test_judge_path_registry -b` | exit 0, `Ran 136 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` | first run exit 1: `mktemp: mkdtemp failed ... Operation not permitted` (session sandbox). Re-run with a `mktemp` shim on `PATH` that creates under `$TMPDIR`: exit 0, 27 `ok`, 0 `not ok` |
| `python3 -S -m specfuse.loop.release_milestone 1.2` | exit 2, `version '1.2' is not X.Y.Z` |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0, one warning (52 acceptance criteria in the gate, above 20) |

`python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0255/G1-CLOSE` printed nothing, exit 0.
The `doc` gate `artifact-changed` is a git command and was left to the driver.

The full suite and the other `tier: broad` gates were not run by this session. `events.jsonl`
records the driver's last broad run (2026-12-13 03:29) as `ok: true` with nothing failing.

### Mutation probe

Each probe is one text substitution in a copy of the tree, followed by both test modules of the
oracle. A `git` shim on `PATH` answered `rev-parse --show-toplevel` for the copy's root where real
git could not. The unmodified copy ran 126 tests with none failing.

**Fourth close's rows, re-run.** All 41 rows of `MUTATIONS-T10.md` (20 `r`, 5 `f`, 15 `g`, 1 `a`)
were caught, by the tests the table names or by those plus others. That covers the 22 rows the
fourth close called contrary to wording, the 14 it called arguably contrary, and the release-commit
skip (#3720, `r15`).

The fourth close's other rows that broke no clause sentence were also re-run: `--from` ignored and
the report line omitting the milestone are now caught; `--repo` ignored, the dry run's summary
count, the order of preview lines, `-F` sent as `-f`, and the config read relative to the working
directory are still uncaught, as is the equivalent preview append. The `version_sources` row was
not re-run.

**New substitutions:** 51, none of which appears in `MUTATIONS-T10.md`; 24 caught, 27 not. They
were not compared with the third close's 90 or T09's table, which are not persisted anywhere this
close could read.

**Uncaught and contrary to clause wording (9, in five places):**

| Id | Substitution | Clause | Unmodified code |
|---|---|---|---|
| p01 | release name matched as `\w+`, so a hyphenated name is not a release commit | 1 | probed: `specfuse-loop 0.2.0 (#4)` is found |
| p30 | slipped list and close skipped when nothing shipped | 3 | probed: an existing `v0.2.0` with only open issues is listed as slipped and closed |
| p31 | close skipped when nothing shipped | 3 | same probe |
| p33 | close skipped when nothing was tagged in this run | 3 | same probe |
| p50 | default URL lost when the file sets only `release_name` | 4 | probed: GitHub release URL used |
| p51 | `release_name` ignored unless `release_url` is set | 4 | probed: name used |
| p70 | milestone versions ordered ignoring the major | 6 | probed: `v0.36.0` chosen over `v1.0.0` |
| p71 | roadmap line not written when no milestone is open | 6 | probed: written |
| p72 | `github_issue` not written when no milestone is open | 6 | probed: written |

p01 matters in this repository: its release commits read `chore(release): specfuse-loop X.Y.Z`,
and the only `<name>` any test uses is `widget`. Every `TestWording` and `FakeGitHub` fixture with
an existing release milestone has something shipped.

**Uncaught, contrary only on a stricter reading (6):** the close or the next milestone skipped
after a failed call (p32, p35; the clause does not speak of partial failure); an issue on a
non-release milestone such as `backlog` not re-milestoned (p38; the move sentence names "another
release's milestone"); a `v0.2.0-rc` milestone taken for `v0.2.0` (p42); a detail section with a
tracking line but no `**Status:` line refused, or given a second issue (p74, p77).

**Uncaught, not counted as gaps (12):** contrived, or a re-wording of a caught row (p20 query cap,
p21 key pattern, p52 only first `{tag}`, p53 literal name); no clause wording broken (p02, p03,
p16, p18, p19, p37); no change in output (p07, p13).

**Caught (24), by clause:** release-commit and previous-commit selection, the dry-run branch and
its candidate lines (1); keyword scanning, `fix` numbers, the trailing PR position, plan reading,
work-unit reading, state reasons (2); next-milestone rules, moves, failure exit codes, version
validation (3); job order, history depth, the run line (5); reuse versus create, plan writes,
partial-failure handling, the printed command, the issue body, the "none open" message (6).

## Definition of done, clause by clause

| Clause | Test class | Earlier findings | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`, `test_preview_*`); `TestCandidates` | First close #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons`. #3712, #3714, #3715, **discharged** by `test_since_skips_an_earlier_commit_of_the_same_version`, `test_skip_line_names_why_and_reasons`, `test_issue_linked_several_ways_prints_every_reason`, `test_only_first_parent_commits_are_read`. Fourth close #3718, **discharged** by the `test_preview_*` tests and `test_running_the_module_exits_with_mains_status` | **Not met:** p01, a hyphenated `<name>` is untested |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | First close: none. #3713, **discharged** by the keyword-in-subject, `fixes`/`resolves` and bare-reference tests. #3719, **discharged** by the tests behind r05–r14. #3720, **discharged** by `test_a_release_commits_own_links_are_not_read` against the narrowed wording | Proven at the grain probed |
| 3. Writes | `TestWrites`; `TestFailures`; `TestMilestoneEdges`; exit 2 by `TestDryRun` | First close #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone` (wording narrowed, PLAN.md decision 10). #3716, **discharged** by `test_every_failed_call_is_named` and `test_open_pull_request_is_not_slipped`. #3721, **discharged** by `test_running_the_module_exits_with_mains_status` and `test_next_minor_keeps_the_major` | **Not met:** p30, p31, p33 |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | First close: none. #3722, **discharged** by `test_release_url_alone_is_used` | **Not met:** p50, p51 |
| 5. Release workflow | `TestReleaseWorkflow` | none | Proven, by reading the workflow as text. Not observed on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | First close #3711, **discharged** by `SkillStepsTest` and `test_wrapped_status_paragraph_stays_whole`. #3717, **discharged** by `test_asks_for_open_milestones_only`. #3723, **discharged** by `test_only_the_features_own_section_and_plan_are_used` and `test_running_the_module_exits_with_mains_status` | **Not met:** p70, p71, p72, and the `github_issue` point below |

**`github_issue` already present.** Probe on unmodified code: with `github_issue: 3` in `PLAN.md`
and no tracking line, the helper creates #42, records it in the roadmap, and leaves `PLAN.md` at 3.
WU-05 asks for the write only when the key is absent. Clause 6 says it "writes `github_issue: N`
into the feature's PLAN.md when it exists".

Reading applied to clause 2, as in earlier closes: "PLAN.md (or one of its work units)" means the
feature is done when `PLAN.md` is, and work units contribute `github_issue`.

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

## What happened

- T01 needed two attempts: the gate's `feature_oracle` names a test module only T05 creates.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it.
- Closes and judges one to four: `not_met`. T06–T09 did the follow-up work after the first three.
- The feature merged `active` after the fourth (PLAN.md decision 13). Release 0.36.0 carries it
  (`CHANGELOG.md`, `[0.36.0+umbrella.0.17.0] - 2026-12-03`).
- T10 added tests for the fourth close's rows and committed `MUTATIONS-T10.md`.
- After T10, two broad runs were red (01:13, 02:39) and the last was green (03:29); the gate was
  reopened after a broad-run timeout. A terminal-judge-editing stop also fired at 01:30 naming
  rule files in the gate diff.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`; judge figures are
`judged.judge_cost_usd`.

| Unit | Planned USD | Actual USD | Actual / planned | Attempts |
|---|---|---|---|---|
| T01 | 3.00 | 0.67 | 22% | 2 (0.33 failed, 0.34 passed) |
| T02 | 3.00 | 0.40 | 13% | 1 |
| T03 | 3.50 | 0.49 | 14% | 1 |
| T04 | 1.50 | 0.29 | 19% | 1 |
| T05 | 3.00 | 0.39 | 13% | 1 |
| T06 | 2.00 | 0.31 | 15% | 1 |
| T07 | 2.00 | 0.16 | 8% | 1 |
| T08 | 2.00 | 0.32 | 16% | 1 |
| T09 | 4.00 | 1.01 | 25% | 1 |
| T10 | 5.00 | 0.80 | 16% | 1 |
| Implementation total | 29.00 | 4.85 | 17% | 11 |
| G1-CLOSE, runs one to four | 5.00 | 6.44 (1.55, 1.40, 1.55, 1.93) | 129% | 4 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Terminal judge, four runs | none | 1.78 (0.39, 0.35, 0.57, 0.47) | - | 4 |
| Total recorded | 34.00 | 13.07 | 38% so far | |

The close line is overrun: four recorded closes cost 6.44 against 5.00. Closes and judges together
(8.22) exceed the implementation spend (4.85). The recorded total is within the gate's
`cost_budget_usd: 34.00`. Broad runs record no dollar cost.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

Red broad runs are gate-level events, not unit attempts. The four `not_met` verdicts are recorded
as passed close attempts.

## Consumer-visible contract changes

All five were recorded by the first close with `changelog_fragments add`, tracing to
`FEAT-LOOP-2026-0255`. Release 0.36.0 folded the fragments into `CHANGELOG.md`, where each entry
carries that ID, so none was added again. T06 and T07 changed only behaviour of these items before
that release, and T08–T10 only tests. Human acknowledgment of this list is not recorded in
anything this close read.

This close added one fragment, class `changed`, clarifying item 4: `github_issue:` is added to a
`PLAN.md` only when it has none. `specfuse lint --closing` (close-k) failed without it, because
the guard reads only `[Unreleased]` and `changelog.d/`, not the released section that holds the
original entries. The operator may drop the fragment if the note is unwanted in the next release.

1. **Added:** module `specfuse.loop.release_milestone` (`X.Y.Z`, `--dry-run`, `--from`,
   `--repo`; exit 0, 1, 2). It writes comments and milestones on GitHub.
2. **Added:** `.specfuse/release.yml` keys `release_name` and `release_url`.
3. **Added:** `release.yml` job `tag-milestone` (`issues: write`, `pull-requests: read`).
4. **Added:** module `specfuse.loop.feature_tracking <FEAT-ID>`. It creates and edits GitHub
   issues and edits the roadmap and `PLAN.md`.
5. **Changed:** `/pick-feature` runs `feature_tracking` on a pick; `/draft-feature` writes
   `github_issue:`.

## What the loop did NOT verify

- **Whether `gh api` accepts the exact GraphQL, POST and PATCH argument shapes** the stub runner
  recorded. No unit called GitHub. The same holds for `feature_tracking`'s `gh issue create`,
  `gh issue edit --milestone` and milestone list. No test pins that the milestone number is sent
  with `-F`. See PLAN.md's post-merge checklist, "Read-only live check" (reads) and "The first
  release after merge" (writes). Neither line covers `feature_tracking`'s calls.
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its permissions
  suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The first release
  after merge". That release, 0.36.0, is now cut according to `CHANGELOG.md`, so the line is due;
  this close did not look at the job's run or the milestones.
- **The generator switch-over.** The generator still runs its own script as far as this close
  knows, and the ported rules were not compared against it. See PLAN.md's post-merge checklist,
  "Generator".
- **Pre-release versions.** The fourth close's probe showed `chore(release): 0.2.0-rc1` accepted
  as the release commit of `0.2.0`; `release.yml` also triggers on suffixed tags, for which the
  module would exit 2. No checklist line.
- **`/pick-feature` and `/draft-feature` followed in a live session.** `SkillStepsTest` reads the
  text only.
- **This repository's real history.** No probe of a past release was run.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **Completeness of any mutation set.** The substitutions are chosen by hand. Each of the last
  four closes found uncaught ones that the round before had not tried.

## Lessons

Staged in `LEARNINGS-pending.md`.
