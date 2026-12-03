# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). The findings of both earlier closes are discharged, all 60 tests of the
gate's oracle pass, and no test is skipped. `GATE-01.md` also says every clause is proven by a test
class. This close made 90 substitutions in temporary copies of the code, a wider set than the
second close tried, and found wording in clauses 1, 2, 3 and 6 that can be broken with no test
failing. Probes and reading show the shipped code behaves as that wording says. The gap is in the
proof, not in behaviour. `FOLLOW-UPS.md` has one entry per clause. The second close's probe did
not try these substitutions, so they are not new defects introduced since.

## Measurements

All lines below were run in this close (the third close of the gate) unless marked otherwise. No
git command was typed; the tests and probes run git themselves, in temporary repositories. Probe
scripts and mutated copies lived under `$TMPDIR`. No source or test file in the checkout was
edited.

carried forward: 0 criteria, re-measured: 36

For T01#1, T02#1, T03#1, T04#1, T05#1, T06#1 and T07#1 only the "passes" half was re-measured; see
`## What the loop did NOT verify`.

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 60 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency tests.test_judge_path_registry -b` | exit 0, `Ran 81 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` | first run exit 1: `mktemp: mkdtemp failed ... Operation not permitted` (session sandbox). Re-run with a `mktemp` shim on `PATH` that creates under `$TMPDIR`: exit 0, 27 `ok`, no `not ok` |
| `python3 -S -m specfuse.loop.release_milestone 1.2` (no site-packages, as the CI job installs nothing) | exit 2, `version '1.2' is not X.Y.Z` |
| `load_bump_version().load_release_config(Path.cwd())` and `release_milestone.wording(...)` on this repository's `.specfuse/release.yml` | exit 0: `tag_prefix` `v`, 4 version sources; `specfuse-loop` and the PyPI template |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0, one warning (36 acceptance criteria in the gate, above 20) |

`python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0255/G1-CLOSE` printed nothing, exit 0.
The `doc` gate `artifact-changed` is a git command and was left to the driver.

The full suite and the other `tier: broad` gates were not run by this session. Quoted from
`events.jsonl`: the driver's broad run at 17:07, after T08, was green (`tests` 520.9 s, all other
broad gates ok).

### Mutation probe: breaking behaviour in a temporary copy

Each probe is one text substitution in a copy of the tree, followed by both test modules of the
oracle. The copy is not a git repository, so a `git` shim on `PATH` answered
`rev-parse --show-toplevel` for the copy's root only. With it the unmodified copy had no failing
test (the first pass without the shim had one, `test_this_repository_wording`; its two
substitutions were repeated with the shim and are caught).

90 substitutions: 83 caught, 7 not caught.

**T08's tests, each under the mutation its criterion names:**

| T08 criterion | Substitution | Newly failing test |
|---|---|---|
| 1 | `elif m.group(1) != version:` to `else:` | `test_since_skips_an_earlier_commit_of_the_same_version` |
| 2 | drop ` ({reasons})` from the `skip` line | `test_skip_line_names_why_and_reasons` |
| 3 | scan closing keywords in the body only | `test_closing_keyword_in_subject` |
| 4 | remove the `fix(?:e[sd])?` alternative; remove `resolve[sd]?` | `test_fix_and_resolve_keywords`, both |
| 5 | `if FIX_SUBJECT.match(subject):` to `if True:` | `test_bare_reference_in_non_fix_subject_is_not_a_link` |
| 6 | `refs[:-1] if pr else refs` to `refs[:-1]` | `test_fix_subject_without_trailing_pr_links_its_issue` |
| 7 | none named in the criterion | `test_no_feature_folder_records_the_line_and_writes_no_plan` passes on the checkout |

T08#8: the oracle passes, and the unit's `files_touched` in `events.jsonl` lists the two test
files plus the driver's own two feature-folder files.

**Not caught:**

| Substitution | Clause | Wording it breaks |
|---|---|---|
| print only the first reason of a candidate | 1 | "with the reasons it is linked" |
| drop `--first-parent` from the range log in `collect` | 2 | "a first-parent commit in the range links it" |
| drop `--first-parent` from the previous-release search in `_history` | 1, 2 | the range is defined on first-parent history |
| print only the first failure | 3 | "1 when a GitHub call failed (each named)" |
| list open pull requests on the milestone as slipped too | 3 | "open issues on the milestone are printed as slipped" |
| query `milestones?state=all` in `feature_tracking` | 6 | "the lowest-versioned open `vX.Y.Z` milestone" |
| let a commit's closing keyword name its own trailing PR | none | no clause sentence states this; a pull request is skipped by eligibility anyway. No follow-up |

**Caught**, by clause: the different-version rule, the named release-commit shape, the range end,
reasons on `would`, `skip` and `ok` lines, the three preview lines, one line per shipped issue and
the dry run writing nothing (1); each of the four links, each keyword form, the `fix` restriction,
the trailing-PR exclusion, the done-status and already-done rules, unkeyed comparison and each
eligibility rule (2); milestone creation, its condition and due date, comment link, marker, order
and single posting, the moved-from text, slipped, close, next milestone and its conditions, exit
codes 1 and 2 (3); name, URL, both placeholders, both defaults and this repository's file (4);
`needs`, `issues: write`, full history and the command (5); reuse, lowest numeric version,
milestone edit, "none open" message, both file writes and their placement, exit 2, the printed
command, writing nothing on failure and both skill steps (6).

### Probe: the behaviour behind the rows not caught

Temporary repository and stub GitHub through the test classes, unmodified code:

- a merged side branch holding `chore(release): 0.1.5` and `closes #50`, with `closes #51` on the
  main line: the dry run for `0.2.0` lists #51 only, and the side release commit is not taken as
  the previous release (the range starts at `0.1.0`; #51 alone is listed).
- #12 linked three ways prints
  `would tag v0.2.0: #12 issue 12 (<sha> closes it, fix #40 names it, #40 closes it (GitHub))`.
- two failing comment posts: exit 1, two `FAILED` lines, #21 and #22.
- an open issue #30 and an open pull request #31 on the milestone: only #30 is printed as slipped.
- `feature_tracking` calls `gh api repos/{owner}/{repo}/milestones?state=open&per_page=100`.

## Definition of done, clause by clause

| Clause | Test class | Earlier findings | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`); `TestCandidates.test_skip_line_names_why_and_reasons` | First close #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons`. Second close #3712, **discharged** by `test_since_skips_an_earlier_commit_of_the_same_version` and the skip-line test | **Not met:** printing all of a candidate's reasons has no test |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | First close: none. Second close #3713, **discharged** by the keyword-in-subject, `fixes`/`resolves`, bare-reference and no-trailing-PR tests | **Not met:** "first-parent" has no test |
| 3. Writes | `TestWrites`; exit 2 by `TestDryRun` | First close #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone`, against the wording narrowed by PLAN.md decision 10. Second close: none | **Not met:** "each named" (with two or more failures) and slipped meaning issues only have no test |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | none | Proven. Reading applied: the comment names and links, the milestone description names only. `test_bump_version_reads_the_file_unchanged` uses a fixture file; the real file was read by the command above |
| 5. Release workflow | `TestReleaseWorkflow` | none | Proven, by reading the workflow as text. Not run on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | First close #3711, **discharged** by `SkillStepsTest` and `test_wrapped_status_paragraph_stays_whole`. Second close: the optional no-`PLAN.md` case is now `test_no_feature_folder_records_the_line_and_writes_no_plan` | **Not met:** "open" in the milestone choice has no test (the stub returns its list whatever the query asks) |

Reading applied to clause 2, as in both earlier closes: "PLAN.md (or one of its work units)" means
the feature is done when `PLAN.md` is, and work units contribute `github_issue`.

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

One unit criterion was met differently from its wording: T06#3 allows existing tests to change
only for the reasons suffix, and T06's note in `PROGRESS.md` records that three older dry-run
tests also needed their expected call lists updated.

## What happened

- T01 needed two attempts: the gate's `feature_oracle` names a test module only T05 creates.
- Two broad runs were red (14:10, a module classification missing; 14:27, `tests` ran 900.1 s,
  matching the 900 s cap, cause of the slowness not established). The later ones were green.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it.
- First close and judge: `not_met`, follow-ups #3709, #3710, #3711; T06 and T07 did the work.
- Second close and judge: `not_met`, follow-ups #3712, #3713; T08 added tests only.
- This close widened the mutation set and found further untested wording.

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
| Implementation total | 20.00 | 3.04 | 15% | 9 |
| G1-CLOSE, first run | 5.00 | 1.55 | 31% | 1 |
| Terminal judge, first run | none | 0.39 | - | 1 |
| G1-CLOSE, second run | (same 5.00 line) | 1.40 | - | 1 |
| Terminal judge, second run | none | 0.35 | - | 1 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Total recorded | 25.00 | 6.75 | 27% so far | |

The two recorded closes cost 2.96, 59% of the 5.00 close line, before this run. Closes and judges
together (3.71) already exceed the implementation spend (3.04). The total is within the gate's
`cost_budget_usd: 28.00`. Broad runs record durations, not dollars.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The two red broad runs are gate-level events, not unit attempts. The two `not_met` verdicts are
recorded as passed close attempts.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0255`, written by the first close with `changelog_fragments add`; all five are
present. T06 and T07 changed only behaviour of these unreleased items and T08 only tests, so no
fragment was added.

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
  `gh issue edit --milestone` and milestone list. One doubt from reading the code: every trailing
  `(#M)` is queried as a pull request, up to 40 per query, and a failed query loses that group's
  closing references (exit 1). If GitHub answers a non-PR number with an error, one such subject
  would do that. See PLAN.md's post-merge checklist, "Read-only live check" (reads) and "The first
  release after merge" (writes). Neither line covers `feature_tracking`'s calls.
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its permissions
  suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The first release
  after merge".
- **The generator switch-over.** The generator still runs its own script, and this close did not
  compare the ported rules against it. See PLAN.md's post-merge checklist, "Generator".
- **`/pick-feature` and `/draft-feature` followed in a live session.** `SkillStepsTest` reads the
  text only. No checklist line.
- **This repository's real history.** The second close's git-only probe of 0.35.0 was not re-run.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **The "fails before" half** of T01#1, T02#1, T03#1, T04#1, T05#1, T06#1 and T07#1 was not
  re-run in this close. All `GATE-01-CRITERIA.md` entries are left as the driver wrote them.
- **Completeness of the mutation set.** The 90 substitutions were chosen by reading the clauses;
  they do not show that no other wording is untested.

## Lessons

Staged in `LEARNINGS-pending.md`.
