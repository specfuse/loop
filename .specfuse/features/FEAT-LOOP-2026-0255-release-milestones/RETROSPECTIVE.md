<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`met` (advisory). The three clauses narrowed after the sixth close (PLAN.md decision 15) match the
unmodified code. All 132 tests of the gate's oracle pass and none is skipped. Three substitutions
survive with the code behaving as the clause says, so they are proof gaps and follow-ups under
`GATE-01.md`: two already tracked (#3752, #3753) and one new (`FOLLOW-UPS.md`). One sentence of
clause 2 has a second grammatical reading that the code does not satisfy; it is set out under
"Measurements" so that it can be judged.

## Measurements

All lines below were run in this close (the seventh of the gate) unless a line says otherwise. No
git command was typed; the tests and probes run git themselves. Probe scripts and the mutated copy
lived under `$TMPDIR`. No source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 58

That line is the driver's accounting. In substance, the worklist's 15 invalidated criteria are
listed one by one below, the other "passes" criteria are covered by the same oracles, and the
"fails before" halves were not re-run. No work unit has run since the sixth close.

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 132 tests`, `OK` with no skip count.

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
exit 0. The `doc` gate `artifact-changed` is a git command and was left to the driver. This
session did not run the full suite, the bats suites or any other `tier: broad` gate. The driver's
broad run of 2026-12-13 05:04 (`GATE-01.md`, `events.jsonl`) reports every gate `ok`, including
`tests`, `coverage`, `sync-scaffold-bats` and `sync-scaffold-symlinks-bats`.

### Re-verification worklist

| Criteria | Evidence this close |
|---|---|
| T01#2, T01#3 | `TestDryRun`, in the feature oracle |
| T02#2, T02#3 | `TestCandidates`, in the feature oracle |
| T02#4 | `tests.test_release_milestone`, in the 139-test command |
| T03#2, T03#3 | `TestWrites`, `TestFailures`, in the feature oracle |
| T03#4 | `TestWording`, in the feature oracle. Its criterion's "and description" holds for the name, not the URL: clause 4 was narrowed to say so |
| T03#5, T04#4 | the 139-test command |
| T04#2, T04#3 | `TestReleaseWorkflow`, in the feature oracle |
| T05#2 | `FeatureTrackingTest`, in the feature oracle |
| T05#3 | the two `diff` commands |
| T05#4 | not run here (bats is `tier: broad`); taken from the driver's broad run above |

`GATE-01-CRITERIA.md` was not edited: it is not one of this unit's permitted surfaces.

### Narrowed clauses against the code and tests

| Narrowed sentence | Code | Test that fails when it is broken |
|---|---|---|
| Clause 3: a closed `vX.(Y+1).0` is not recreated | `next_milestone` returns nothing when any milestone has that title | n1: `TestWrites.test_existing_closed_next_milestone_is_not_recreated` |
| Clause 4: a created milestone's description names `release_name`, without a link | both descriptions use the name only | n2, n3, n6: `TestWording` |
| Clause 4: an existing milestone keeps its own description | the only PATCH on an existing milestone sends `state=closed` | n5 (separate rewrite) caught; **n4 (description added to the closing PATCH) survives** |
| Clause 6: first 100 open milestones | one call, `state=open&per_page=100` | n7: `FeatureTrackingTest.test_asks_for_open_milestones_only` |

Direct probe of the unmodified code, clause 4: an open `v0.2.0` described `hand written`, then a
run of `0.2.0`. Exit 0, one PATCH on the milestone, description still `hand written`.

### Mutation probe

One text substitution each in a copy of the tree, then both test modules of the oracle, with a
`git` shim answering `rev-parse --show-toplevel` for the copy's root. The unmodified copy ran 132
tests with none failing. This probe was aimed at the narrowed sentences; it is not a new sweep,
and the earlier closes' other rows were not re-run.

| Id | Substitution | Result |
|---|---|---|
| n1 | a closed next milestone does not block creating it again | caught |
| n2 | release milestone description links `release_url` | caught |
| n3 | next milestone description links `release_url` | caught |
| n4 | closing PATCH also rewrites the description | **survives** (new follow-up) |
| n5 | existing milestone's description rewritten before tagging | caught |
| n6 | description drops `release_name` | caught |
| n7 | `feature_tracking` reads 30 open milestones | caught |
| n8 | `{tag}` not filled in the URL | caught |
| q02 | previous release must have a lower version, not a different one | survives (#3752 or #3753, clause 1) |
| q09 | time-zone offsets dropped from the one-hour rule | survives (the other of the two, clause 2) |

For q02 and q09 the sixth close probed the unmodified code and found it behaving as the clauses
say; no work unit has changed it since.

### Two readings of clause 2

Clause 2 names "the `github_issue` of a feature whose PLAN.md (or one of its work units) reached
`status: done` in the range". Probe of the unmodified code: PLAN.md `active`, a work unit `done`
with `github_issue: 31`, then a release. Result: `0 candidate(s)`.

- **Reading applied here, as in earlier closes:** the parenthesis says where `github_issue` may be
  named; "done" is a property of the feature. The same clause compares "already done" by
  *feature* ID, PLAN.md decision 1 says "a feature reaching `done` in the range naming it in
  `github_issue`", and WU-02 says "A feature counts when its `PLAN.md` ... says `status: done`".
  Under it the code holds, and `TestCandidates.test_every_work_unit_of_a_feature_reaching_done`
  asserts it.
- **Other reading:** a work unit reaching `done` is enough by itself. Under it the code does not
  do what the clause says.

### One case not counted against clause 6

A roadmap detail section with no `**Status:` line makes `feature_tracking` exit 2 with no `gh`
call, rather than create an issue. All 26 detail sections in this repository's roadmap have the
line, so this is treated as a malformed section.

## Definition of done, clause by clause

| Clause | Test class | Earlier findings | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`, `test_preview_*`); `TestCandidates` | First close #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons`. Fifth close #3744, **discharged** by `test_hyphenated_release_name_is_a_release_commit` | Code holds. Proof gap q02, tracked |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | First close: none. Release-commit skip (#3720) proven by `test_a_release_commits_own_links_are_not_read` | Holds under the reading above. Proof gap q09, tracked |
| 3. Writes | `TestWrites`; `TestFailures`; `TestMilestoneEdges`; exit 2 by `TestDryRun` | First close #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone` (wording narrowed, decision 10). Fifth close #3745, **discharged** by `test_nothing_shipped_still_slips_and_closes_the_release_milestone`. Sixth close closed-next-milestone point, **discharged** by the narrowed clause and `test_existing_closed_next_milestone_is_not_recreated` | Holds |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | First close: none. Fifth close #3746, **discharged** by `test_release_name_alone_keeps_the_default_url`. Sixth close missing-link point, **discharged** by the narrowed clause and `TestWording` | Code holds. New proof gap n4 |
| 5. Release workflow | `TestReleaseWorkflow` | none | Holds, by reading the workflow as text. Not observed on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | First close #3711, **discharged** by `SkillStepsTest` and `test_wrapped_status_paragraph_stays_whole`. Fifth close #3747, **discharged** by `test_lower_major_milestone_is_chosen` and `test_no_open_milestone_still_records_the_issue`. `github_issue` wording point, **discharged** by decision 14 and `test_existing_github_issue_is_left_as_is`. Sixth close 100-milestone point, **discharged** by the narrowed clause and `test_asks_for_open_milestones_only` | Holds |

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

## What happened

- T01 needed two attempts: the gate's `feature_oracle` names a test module only T05 creates.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it.
- Closes and judges one to six: `not_met`. T06–T11 did the follow-up work between them.
- The feature merged `active` after the fourth (PLAN.md decision 13). Release 0.36.0 carries it.
- After the fifth, the definition of done was changed so that a proof gap with correct code is a
  follow-up (decision 14), and T11 closed the four gaps.
- After the sixth, clauses 3, 4 and 6 were narrowed to the code (decision 15). No unit ran.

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
| G1-CLOSE, runs one to six | 5.00 | 9.60 (1.55, 1.40, 1.55, 1.93, 1.64, 1.51) | 192% | 6 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Terminal judge, six runs | none | 2.60 (0.39, 0.35, 0.57, 0.47, 0.36, 0.46) | - | 6 |
| Total recorded | 37.00 | 17.37 | 47% so far | |

The close line is overrun. Closes and judges together (12.20) are more than twice the
implementation spend. The recorded total is within `cost_budget_usd: 40.00`. Broad runs record no
dollar cost.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The six `not_met` verdicts are recorded as passed close attempts.

## Consumer-visible contract changes

All five were recorded by the first close with `changelog_fragments add`, tracing to
`FEAT-LOOP-2026-0255`; release 0.36.0 folded them into `CHANGELOG.md`. Two `changed` fragments in
`changelog.d/` clarify items 2 and 4. No code has changed since, so this close adds no fragment.
Human acknowledgment of this list is not recorded in anything this close read.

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
