# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). The six substitutions behind the third close's follow-ups (#3714–#3717) are
now caught, all 94 tests of the gate's oracle pass, and no test is skipped. `GATE-01.md` also says
every clause is proven by a test class. A new set of substitutions found wording in clauses 1, 2,
3, 4 and 6 that can still be broken with no test failing. Where this close probed or read the
unmodified code for those rows, it behaves as the wording says. One further point is not a plain
proof gap: the code never reads a link from a release commit itself, and clause 2 does not say so.
`FOLLOW-UPS.md` has the entries.

For PLAN.md decision 12: apart from the release-commit entry, what is left is proof gaps.

## Measurements

All lines below were run in this close (the fourth of the gate) unless marked otherwise. No git
command was typed; the tests and probes run git themselves. Probe scripts and mutated copies lived
under `$TMPDIR`. No source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 43

That line is the driver's accounting of the 43 entries. In substance, the "passes" half of the
unit criteria was re-run through the oracles below. The "fails before" halves were not re-run, and
the mutation table T09#5 and T09#6 ask for could not be audited (see
`## What the loop did NOT verify`).

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 94 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency tests.test_judge_path_registry -b` | exit 0, `Ran 110 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` | first run exit 1: `mktemp: mkdtemp failed ... Operation not permitted` (session sandbox). Re-run with a `mktemp` shim on `PATH` that creates under `$TMPDIR`: exit 0, 27 `ok`, 0 `not ok` |
| `python3 -S -m specfuse.loop.release_milestone 1.2` | exit 2, `version '1.2' is not X.Y.Z` |
| `load_bump_version().load_release_config(Path.cwd())` and `release_milestone.wording(...)` on this repository's `.specfuse/release.yml` | exit 0: `tag_prefix` `v`, 4 version sources; `specfuse-loop` and the PyPI template |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0, one warning (43 acceptance criteria in the gate, above 20) |

`python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0255/G1-CLOSE` printed nothing, exit 0.
The `doc` gate `artifact-changed` is a git command and was left to the driver.

The full suite and the other `tier: broad` gates were not run by this session. `events.jsonl`
records the driver's broad run at 23:31, after T09, as `ok: true` with nothing failing.

### Mutation probe

Each probe is one text substitution in a copy of the tree, followed by both test modules of the
oracle. A `git` shim on `PATH` answered `rev-parse --show-toplevel` for the copy's root. The
unmodified copy ran 94 tests with none failing.

**Earlier findings, re-run:** 13 substitutions, all caught.

| Substitution | Newly failing test (first) |
|---|---|
| #3714: print only the first reason | `test_issue_linked_several_ways_prints_every_reason` |
| #3715: drop `--first-parent` in `collect` | `test_only_first_parent_commits_are_read` |
| #3715: drop `--first-parent` in `_history` | `test_only_first_parent_commits_are_read` |
| #3716: `failures[:1]` | `test_every_failed_call_is_named` |
| #3716: `if True:` for the pull-request filter | `test_open_pull_request_is_not_slipped` |
| #3717: `state=all` | `test_asks_for_open_milestones_only` |
| T08#1 to T08#6 (seven substitutions, T08#4 being two) | the tests T08 added |

**New substitutions:** 113, written for this close; 67 caught, 46 not.

**What is new relative to the earlier sets.** T09's RESULT table is not in `events.jsonl`: its
`attempt_outcome` carries no notes, and the `PROGRESS.md` summary stops at "Added tests in the two
test modules closing". So a substitution-by-substitution comparison with T09's set was not
possible. What can be said: none of the 46 uncaught is caught by T09's tests, and none is among
the third close's seven uncaught rows. T09 either did not try them or did not count them. Some of
the 67 caught ones repeat categories the third close listed; no novelty is claimed for those.

**Uncaught and contrary to clause wording (22):**

| Substitution | Clause | Unmodified code |
|---|---|---|
| delete the `if __name__ == "__main__"` block of `release_milestone` | 1, 3 | `python3 -m` run: exit 2 on a bad version |
| `sys.exit(main())` to `main()` in `release_milestone` | 3 | same run |
| dry run previews "would close" for an already closed milestone | 1 | probed: not printed |
| dry-run preview ignores existing milestones (`after_run = []`) | 1 | probed: no "would create" for an existing one |
| dry-run preview counts candidates instead of shipped issues | 1, 3 | probed: an open-only candidate previews no `vX.Y.Z` |
| `FIX_SUBJECT` becomes `^fix` | 2 | probed: `fixup:` and `fix typo` subjects link nothing |
| `FIX_SUBJECT` needs no colon | 2 | same probe |
| a bare `#N` in a `fix` subject counts, without parentheses | 2 | probed: `fix: y #9` links nothing |
| any status other than `active` counts as done | 2 | probed: a `planned` plan yields nothing |
| any `.md` in the feature folder is read as a plan | 2 | probed: a `done` work unit under a `planned` plan yields nothing |
| every `.md` beside `PLAN.md` is read as a work unit | 2 | probed: a retrospective's `github_issue` yields nothing |
| plans are read at `HEAD`, not at the release commit | 2 | probed: a later `done` yields nothing |
| work units are read at `HEAD`, not at the release commit | 2 | probed: a later work unit yields nothing |
| release time taken from the search start | 2 | probed: with a later `HEAD`, an issue closed after the release is skipped |
| release time taken from the previous release commit | 2, 3 | by reading |
| next milestone's major reset to 0 | 3 | probed: `1.3.0` previews `v1.4.0` |
| `release_url` ignored unless `release_name` is set | 4 | probed: URL alone is used |
| delete the `if __name__ == "__main__"` block of `feature_tracking` | 6 | `python3 -m` run: exit 2 |
| `sys.exit(main())` to `main()` in `feature_tracking` | 6 | same run |
| the feature's section is read from the top of the roadmap | 6 | probed: an earlier section's tracking line is not reused |
| `github_issue` written into every feature's `PLAN.md` | 6 | probed: only the target's changes |
| `github_issue` written into the first `PLAN.md` found | 6 | same probe |

The tests call `main()` in-process, so nothing runs either module as `python3 -m`. In
`FeatureTrackingTest` the target is the first roadmap section and the only feature folder, so
nothing proves that the right section or the right plan is chosen.

**Uncaught, arguably contrary to wording, depending on grain (14):** a failed git command, or an
unreadable origin, raising a non-setup error (3; the clause's parenthesis names three other setup
errors; probed: both exit 2); unpaged milestone list, unpaged slipped list, and a page counter
stuck at 2 (3); an unreadable `gh api` response treated as empty (3); an unreadable milestone list
treated as none, and unreadable `gh issue create` output read as issue 0 (6); only the first
`{version}` filled (4); `**Tracking issue.**` matched mid-line (6); a quoted `status: "done"` not
unquoted, a plan without `feature_id` not identified from its folder, nested `WU-` files read, and
an indented `github_issue:` matched (2).

**Uncaught, no clause sentence broken (8):** `--from` ignored; `--repo` ignored (no clause names
either flag); the dry run's summary count; the order of preview lines; the final report line of
`feature_tracking` omitting the milestone; `-F milestone=` sent as `-f`; `release.yml` config read
relative to the working directory; a `version_sources` entry removed from this repository's file
(clause 4 is about the script reading it; the command above read all four).

**Equivalent (1):** the preview not appending the would-be milestone changes no output.

**Release commits (1):** removing the `RELEASE_SUBJECT` skip in `collect` is uncaught. Probe on
unmodified code: a release commit `chore(release): 0.2.0 (#41)` with `closes #5` in its body
yields 0 candidates and no GraphQL query. WU-01 asks for this skip, and PLAN.md decision 1 ports
the generator's rules. Clause 2 says "a first-parent commit in the range links it", and the
module's own text puts the release commit in the range.

**Caught (67)**, by clause: the dry-run branch, release-commit selection, the dry run reading
comments, issue titles and the header line (1); range bounds, the trailing PR position, unscoped
`fix:`, the required `#`, subject and multiple keywords, plan `github_issue`, the already-done
comparison, comment stripping, committer date, slack, state reasons and every closing reference (2);
exit code 2, milestone creation condition and due date, slipped filtering, comment order, moved
text, marker search, milestone reuse and closing, next-milestone rules and failure reporting (3);
default name, placeholder form, descriptions and this repository's name and URL (4); all six
workflow substitutions (5); version ordering, the milestone query, the named issue, plan write
placement, `gh` failure, exit code, write timing and the `pick-feature` step (6).

## Definition of done, clause by clause

| Clause | Test class | Earlier findings | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`); `TestCandidates` (skip line, all reasons, first parent) | First close #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons`. Second close #3712, **discharged** by `test_since_skips_an_earlier_commit_of_the_same_version` and `test_skip_line_names_why_and_reasons`. Third close #3714 and #3715, **discharged** by `test_issue_linked_several_ways_prints_every_reason` and `test_only_first_parent_commits_are_read` | **Not met:** `python3 -m` and parts of "what it would change" are untested |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | First close: none. Second close #3713, **discharged** by the keyword-in-subject, `fixes`/`resolves`, bare-reference and no-trailing-PR tests. Third close #3715, **discharged** as above | **Not met:** rows above; release commits to be decided |
| 3. Writes | `TestWrites`; `TestFailures`; `TestMilestoneEdges`; exit 2 by `TestDryRun` | First close #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone`, against the wording narrowed by PLAN.md decision 10. Third close #3716, **discharged** by `test_every_failed_call_is_named` and `test_open_pull_request_is_not_slipped` | **Not met:** exit status of the command, and keeping the major in `vX.(Y+1).0`, are untested |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | none | **Not met:** `release_url` without `release_name` is untested. Reading applied: the comment names and links, the milestone description names only |
| 5. Release workflow | `TestReleaseWorkflow` | none | Proven, by reading the workflow as text. Not run on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | First close #3711, **discharged** by `SkillStepsTest` and `test_wrapped_status_paragraph_stays_whole`. Third close #3717, **discharged** by `test_asks_for_open_milestones_only` | **Not met:** `python3 -m`, and choosing the feature's own section and plan, are untested |

Reading applied to clause 2, as in earlier closes: "PLAN.md (or one of its work units)" means the
feature is done when `PLAN.md` is, and work units contribute `github_issue`.

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

One unit criterion was met differently from its wording: T06#3 allows existing tests to change
only for the reasons suffix, and T06's note in `PROGRESS.md` records that three older dry-run
tests also needed their expected call lists updated. T09#6 says every clause-breaking substitution
is caught; the rows above show others that are not.

## What happened

- T01 needed two attempts: the gate's `feature_oracle` names a test module only T05 creates.
- Two broad runs were red (14:10 and 14:27); later ones were green.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it.
- First close and judge: `not_met`, #3709, #3710, #3711; T06 and T07 did the work.
- Second close and judge: `not_met`, #3712, #3713; T08 added tests.
- Third close and judge: `not_met`, #3714–#3717; T09 added tests and swept.
- This close tried further substitutions and again found untested wording.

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
| Implementation total | 24.00 | 4.05 | 17% | 10 |
| G1-CLOSE, first run | 5.00 | 1.55 | 31% | 1 |
| G1-CLOSE, second run | (same 5.00 line) | 1.40 | - | 1 |
| G1-CLOSE, third run | (same 5.00 line) | 1.55 | - | 1 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Terminal judge, three runs | none | 1.31 (0.39, 0.35, 0.57) | - | 3 |
| Total recorded | 29.00 | 9.87 | 34% so far | |

The three recorded closes cost 4.51, 90% of the 5.00 close line, before this run. Closes and
judges together (5.82) exceed the implementation spend (4.05). The recorded total is within the
gate's `cost_budget_usd: 28.00`. Broad runs record no dollar cost.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The two red broad runs are gate-level events, not unit attempts. The three `not_met` verdicts are
recorded as passed close attempts.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0255`, written by the first close with `changelog_fragments add`; all five are
present and `changelog_fragments check` exits 0. T06 and T07 changed only behaviour of these
unreleased items and T08 and T09 only tests, so no fragment was added.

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
  with `-F`. One doubt from reading the code: every trailing `(#M)` is queried as a pull request,
  up to 40 per query, and a failed query loses that group's closing references (exit 1). See
  PLAN.md's post-merge checklist, "Read-only live check" (reads) and "The first release after
  merge" (writes). Neither line covers `feature_tracking`'s calls.
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its permissions
  suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The first release
  after merge".
- **The generator switch-over.** The generator still runs its own script, and this close did not
  compare the ported rules against it. See PLAN.md's post-merge checklist, "Generator".
- **Pre-release versions.** A probe shows `chore(release): 0.2.0-rc1` is accepted as the release
  commit of `0.2.0` (T09 raised this). From reading, `release.yml` also triggers on suffixed tags,
  for which the module would exit 2 and leave `tag-milestone` red. No checklist line.
- **T09's sweep.** Its table is not persisted where this close could read it, so T09#5 (at least
  60 substitutions) and the record behind T09#6 are not confirmed.
- **`/pick-feature` and `/draft-feature` followed in a live session.** `SkillStepsTest` reads the
  text only.
- **This repository's real history.** No probe of a past release was run in this close.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **The "fails before" halves** of the unit criteria that have one were not re-run. All
  `GATE-01-CRITERIA.md` entries are left as the driver wrote them.
- **Completeness of any mutation set.** The substitutions are chosen by hand. Each of the last
  three closes found uncaught ones that the round before had not tried or counted.

## Lessons

Staged in `LEARNINGS-pending.md`.
