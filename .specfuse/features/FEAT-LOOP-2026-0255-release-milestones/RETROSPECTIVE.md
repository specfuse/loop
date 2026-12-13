<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). The fifth close's four proof gaps are closed, all 132 tests of the gate's
oracle pass and none is skipped. The unmodified code nevertheless differs from clause wording:

- **Clause 4.** "The comment and milestone description name `release_name` and link
  `release_url`". The milestone description names `release_name` and links nothing. A milestone
  that already existed keeps its old description. `TestWording` asserts the link-less text, so no
  test fails. No earlier close reported this.
- **Two narrower cases**, found by reading and then probed: with a closed `vX.(Y+1).0` and no open
  release milestone, no next milestone is created (clause 3; a test asserts this); with more than
  100 open milestones, `feature_tracking` reads only the first page (clause 6).

Two further substitutions (clauses 1 and 2) survive with the code correct. Under `GATE-01.md`
those are follow-ups and would not by themselves make the verdict `not_met`. All are in
`FOLLOW-UPS.md`.

## Measurements

All lines below were run in this close (the sixth of the gate). No git command was typed; the
tests and probes run git themselves. Probe scripts and mutated copies lived under `$TMPDIR`. No
source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 58

That line is the driver's accounting. In substance, the "passes" half of the unit criteria was
re-run through the oracles below. The "fails before" halves were not re-run, except as far as the
mutation rows below repeat them.

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 132 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency tests.test_judge_path_registry -b` | exit 0, `Ran 139 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `python3 -S -m specfuse.loop.release_milestone 1.2` | exit 2, `version '1.2' is not X.Y.Z` |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0, one warning (58 acceptance criteria in the gate, above 20) |

`python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0255/G1-CLOSE` printed nothing,
exit 0. The `doc` gate `artifact-changed` is a git command and was left to the driver. The full
suite, the bats suites and the other `tier: broad` gates were not run by this session;
`GATE-01.md` records the driver's last broad run (2026-12-13 04:24) as `ok: true`, nothing failing.

### Direct probes of unmodified code

Each drives the real modules with the stub GitHub of the tests (the paging probe with its own stub).

| Probe | Result |
|---|---|
| `release_url` configured, run `0.2.0` | descriptions: `Issues shipped in gadget 0.2.0.`, `gadget release after 0.2.0.`; no URL |
| same, with an open `v0.2.0` already present | it is closed with its old description, `gadget release after 0.1.0.` |
| closed `v0.3.0` present, no open release milestone, run `0.2.0` | exit 0; only `v0.2.0` created; no open `vX.Y.Z` milestone afterwards |
| 101 open milestones, lowest (`v1.0.0`) on page 2 | one call made; `v2.0.0` chosen |
| release `0.2.1` after `0.3.0` | `0.3.0` taken as the previous release, as clause 1 says |
| release commit at `+02:00`, issue closed 1.5 hours later | skipped as after the release, as clause 2 says |

### Mutation probe

Each probe is one text substitution in a copy of the tree, followed by both test modules of the
oracle, with a `git` shim answering `rev-parse --show-toplevel` for the copy's root. The
unmodified copy ran 132 tests with none failing.

**Fifth close's rows, re-run first.** p01, p30, p31, p33, p50, p51, p70, p71 and p72 are now all
caught:

| Id | Newly failing test |
|---|---|
| p01 | `test_hyphenated_release_name_is_a_release_commit` |
| p30, p31, p33 | `test_nothing_shipped_still_slips_and_closes_the_release_milestone` |
| p50, p51 | `test_release_name_alone_keeps_the_default_url` |
| p70 | `test_lower_major_milestone_is_chosen` |
| p71, p72 | `test_no_open_milestone_still_records_the_issue` |

Of its stricter-reading rows, p77 is now caught; p32, p35, p38, p42 and p74 still survive. p20 is
now caught; p21 and p52 survive. Its other rows had no substitution text to repeat.

**`MUTATIONS-T10.md`.** 18 of its 41 rows were re-run (r01, r03, r05–r08, r11, r12, r15–r17, f03,
f04, g03, g07, g10, g13, g14); all caught. The other 23 were not re-run in this close.

**New substitutions:** 29; 24 caught, 5 not. Some re-word earlier rows. They were not compared with
the third close's or T09's sets, which are not persisted anywhere this close could read.

| Id | Surviving substitution | Reading |
|---|---|---|
| q02 | previous release must have a *lower* version, not a different one | proof gap, clause 1 |
| q09 | time-zone offsets dropped from the one-hour comparison | proof gap, clause 2 |
| q01 | `^` removed from the release pattern | no change in behaviour (`match` anchors) |
| q07 | a PR's own number read as a closing keyword link | contrived, not counted |
| q25 | tracking-issue body quoting joined differently | no clause speaks of the body |

## Definition of done, clause by clause

| Clause | Test class | Earlier findings | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`, `test_preview_*`); `TestCandidates` | First close #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons`. Fifth close #3744, **discharged** by `test_hyphenated_release_name_is_a_release_commit` | Code holds. Proof gap q02 |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | First close: none. Release-commit skip (#3720) proven by `test_a_release_commits_own_links_are_not_read` | Code holds. Proof gap q09 |
| 3. Writes | `TestWrites`; `TestFailures`; `TestMilestoneEdges`; exit 2 by `TestDryRun` | First close #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone` (wording narrowed, PLAN.md decision 10). Fifth close #3745, **discharged** by `test_nothing_shipped_still_slips_and_closes_the_release_milestone` | **Differs** in the closed-next-milestone case |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | First close: none. Fifth close #3746, **discharged** by `test_release_name_alone_keeps_the_default_url` | **Not met:** no link in the milestone description |
| 5. Release workflow | `TestReleaseWorkflow` | none | Proven, by reading the workflow as text. Not observed on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | First close #3711, **discharged** by `SkillStepsTest` and `test_wrapped_status_paragraph_stays_whole`. Fifth close #3747, **discharged** by `test_lower_major_milestone_is_chosen` and `test_no_open_milestone_still_records_the_issue`. Its `github_issue` wording point is **discharged** by the narrowed clause (decision 14) and `test_existing_github_issue_is_left_as_is` | **Differs** above 100 open milestones |

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

WU-10 (criterion 5) and WU-11 (criterion 3) each asked for the URL "in the comment and
description". Both units passed; the tests they added assert a description without it.

Reading applied to clause 2, as in earlier closes: "PLAN.md (or one of its work units)" means the
feature is done when `PLAN.md` is, and work units contribute `github_issue`.

## What happened

- T01 needed two attempts: the gate's `feature_oracle` names a test module only T05 creates.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it.
- Closes and judges one to five: `not_met`. T06–T11 did the follow-up work between them.
- The feature merged `active` after the fourth (PLAN.md decision 13). Release 0.36.0 carries it.
- After the fifth, the definition of done was changed so that a proof gap with correct code is a
  follow-up (decision 14), and T11 closed the four gaps.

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
| T11 | 3.00 | 0.32 | 11% | 1 |
| Implementation total | 32.00 | 5.17 | 16% | 12 |
| G1-CLOSE, runs one to five | 5.00 | 8.08 (1.55, 1.40, 1.55, 1.93, 1.64) | 162% | 5 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Terminal judge, five runs | none | 2.14 (0.39, 0.35, 0.57, 0.47, 0.36) | - | 5 |
| Total recorded | 37.00 | 15.40 | 42% so far | |

The close line is overrun. Closes and judges together (10.22) are about twice the implementation
spend. The recorded total is within `cost_budget_usd: 40.00`. Broad runs record no dollar cost.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The five `not_met` verdicts are recorded as passed close attempts.

## Consumer-visible contract changes

All five were recorded by the first close with `changelog_fragments add`, tracing to
`FEAT-LOOP-2026-0255`; release 0.36.0 folded them into `CHANGELOG.md`. The fifth close added one
`changed` fragment in `changelog.d/` clarifying item 4. T11 changed only tests, so this close adds
no fragment. Human acknowledgment of this list is not recorded in anything this close read.

1. **Added:** module `specfuse.loop.release_milestone` (`X.Y.Z`, `--dry-run`, `--from`,
   `--repo`; exit 0, 1, 2). It writes comments and milestones on GitHub.
2. **Added:** `.specfuse/release.yml` keys `release_name` and `release_url`.
3. **Added:** `release.yml` job `tag-milestone` (`issues: write`, `pull-requests: read`).
4. **Added:** module `specfuse.loop.feature_tracking <FEAT-ID>`. It creates and edits GitHub
   issues and edits the roadmap and `PLAN.md`.
5. **Changed:** `/pick-feature` runs `feature_tracking` on a pick; `/draft-feature` writes
   `github_issue:`.

The released note on `release.yml` keys says they word "the release comment and milestone
description". For `release_url` that holds for the comment only.

## What the loop did NOT verify

- **Whether `gh api` accepts the exact GraphQL, POST and PATCH argument shapes** the stub runner
  recorded. No unit called GitHub. The same holds for `feature_tracking`'s `gh issue create`,
  `gh issue edit --milestone` and milestone list. See PLAN.md's post-merge checklist, "Read-only
  live check" (reads) and "The first release after merge" (writes). Neither line covers
  `feature_tracking`'s calls.
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its permissions
  suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The first release
  after merge". 0.36.0 is that release, so the line is due; this close did not look at the job's
  run or the milestones.
- **The generator switch-over.** The ported rules, including the milestone description's wording,
  were not compared with the generator's script. See PLAN.md's post-merge checklist, "Generator".
- **Re-running an older release after a later one** moved one of its issues. By reading, the run
  moves the issue back. Clause 3's "second run makes no write" was tested for an immediate re-run.
- **Pre-release versions.** `chore(release): 0.2.0-rc1` is accepted as the release commit of
  `0.2.0`; `release.yml` also triggers on suffixed tags, for which the module exits 2. No
  checklist line.
- **`/pick-feature` and `/draft-feature` followed in a live session.** `SkillStepsTest` reads the
  text only.
- **This repository's real history.** No probe of a past release was run.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **Completeness of any mutation set.** The substitutions are chosen by hand.

## Lessons

Staged in `LEARNINGS-pending.md`.
