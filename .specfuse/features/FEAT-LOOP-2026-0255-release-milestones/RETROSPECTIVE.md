# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). The three findings of the first close are discharged, and all 53 tests of
the gate's oracle pass. `GATE-01.md` also says every clause is proven by a test class. This close
removed behaviour from temporary copies of the code, one piece at a time, and found sentences of
clauses 1 and 2 that can be removed with no test failing. Probes show the shipped code behaves as
those sentences say, so the gap is in the proof. `FOLLOW-UPS.md` has one entry per clause.

## Measurements

All lines below were run in this close (the second close of the gate) unless marked otherwise. No
git command was typed; the tests and probes run git themselves, in temporary repositories or
read-only on this checkout. Probe scripts and mutated copies lived under `$TMPDIR`. No source or
test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 28

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 53 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency tests.test_judge_path_registry -b` | exit 0, `Ran 75 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` | first run exit 1: `mktemp: mkdtemp failed ... Operation not permitted` (session sandbox). Re-run with a `mktemp` shim on `PATH` that creates under `$TMPDIR`: exit 0, 27 of 27 `ok` |
| `python3 -S -m specfuse.loop.release_milestone 1.2` (no site-packages, as the CI job installs nothing) | exit 2, `version '1.2' is not X.Y.Z` |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |

The full suite and the other `tier: broad` gates were not run by this session. Quoted from
`events.jsonl`: the driver's broad run at 16:47, after T06 and T07, was green (`tests` 582.5 s,
`coverage` ok).

### Red before, green after

The new tests of this round were run against the driver's pinned build `fc473a5` (taken before
T06 and T07), copied with the current tests into a temporary directory.

| Test | On `fc473a5` | On the checkout |
|---|---|---|
| `TestWrites.test_dry_run_previews_milestone_changes` | FAIL | ok |
| `TestWrites.test_dry_run_already_tagged_line_has_reasons` | FAIL | ok |
| `TestWrites.test_nothing_shipped_creates_no_release_milestone` | ok (pins existing behaviour) | ok |
| `FeatureTrackingTest.test_wrapped_status_paragraph_stays_whole` | FAIL | ok |

Against pinned build `f2f7599` (before T01), both test modules fail to import: neither new module
exists there.

### Probe: removing behaviour from a temporary copy

Each row is one text substitution in a copy of the tree, followed by both test modules of the
oracle. The copy is not a git repository, so `test_this_repository_wording` errors there before
any substitution; a row counts as "caught" only when some other test newly fails.

| Behaviour removed | Clause | Result |
|---|---|---|
| previous release commit must have a different version | 1 | **not caught** |
| reasons on a `skip #N:` line | 1 | **not caught** |
| closing keyword read from the subject (body only left) | 2 | **not caught** |
| `fixes` keyword forms | 2 | **not caught** |
| `resolves` keyword forms | 2 | **not caught** |
| the `fix(...)` restriction on a subject's own `(#N)` (a bare `(#N)` in any subject then counts) | 2 | **not caught** |
| own `(#N)` of a fix subject with no trailing PR number (last reference dropped) | 2 | **not caught** |
| tolerance of a feature with no `PLAN.md` yet | 6 | **not caught** |
| named release-commit shape; dry run writing nothing | 1 | caught |
| fix subject excluding the trailing PR; already-done-at-previous; work-unit `github_issue`; skipping a pull request; skipping not-completed | 2 | caught |
| comment marker check; next milestone only when none open; exit 1 | 3 | caught |
| `{tag}` placeholder; default URL | 4 | caught |
| `needs: publish` | 5 | caught |
| "no open milestone" message; reuse of a named tracking issue; the `pick-feature` step in the scaffold copy | 6 | caught |

The `fix(...)` row is not caught because the only non-fix subject with a reference in the tests,
`docs(roadmap): y (#13)`, carries it as the trailing PR number, which is excluded anyway. The
first close recorded this sentence as proven by `TestDryRun`; that was wrong.

### Probe: the behaviour behind the rows not caught

Temporary repository, stub GitHub, unmodified code:

- history `0.1.0`, ..., `chore(release): 0.2.0`, one commit, `chore(release): widget 0.2.0 (#60)`:
  the previous release found for `0.2.0` is `0.1.0`.
- subjects `docs: a closes #21`, `docs: b fixes #22`, `docs: c Resolved: #23`: all three are
  candidates. `docs: see (#50) later (#51)`: #50 is not. `fix: no pr (#24) here`: #24 is.
- an open #21 prints `skip #21: still open (73d639f02 closes it)`.
- `feature_tracking` with the feature's `PLAN.md` removed: exit 0, the tracking line is written,
  no `PLAN.md` is created.

### Probe: this repository's real history, 0.35.0, git links only

`release_range("0.35.0", "HEAD")` and `collect()` on this checkout, no GitHub call: range
`33342bf9c..a6c65af12`, 11 trailing PR numbers, linked issues #3638, #3639, #3653, #3656, #3657,
#3661, #3666 (via `FEAT-LOOP-2026-0105 done`), #3668, #3674. That is the seven issues of
PLAN.md's post-merge checklist, plus #3638 (named there) and #3653 (not named there). Neither
extra was checked against GitHub. `wording()` returned `specfuse-loop` and the PyPI template, and
`scripts/bump_version.py`'s `load_release_config` on this repository's file returned
`tag_prefix='v'` and 4 version sources.

### Probe: dry run against real run, stub GitHub

With #21 already tagged on an open `v0.2.0` and #22 untagged, the dry run (exit 0, 0 writes)
printed `ok #21: already on v0.2.0 (b07e3db5b closes it)`, `would tag v0.2.0: #22 ...`,
`would close milestone v0.2.0`, `would create milestone v0.3.0`. The real run on the same state
(exit 0, 4 writes) did those things. With both candidates open, the dry run announced only
`would create milestone v0.3.0`, and the real run made only that write.

### Probe: `feature_tracking` on copies of this repository's roadmap

25 detail sections; 24 have no tracking line yet and were each run with a stub `gh` (the other
already names one). 6 have a status paragraph over several lines. All 24 exited 0 and no
paragraph was split. In one, `FEAT-LOOP-2026-0019`, the next section's anchor follows the status
paragraph with no blank line, so the inserted line sits directly above that anchor.

## Definition of done, clause by clause

| Clause | Test class | First close's finding | Result |
|---|---|---|---|
| 1. Dry run | `TestDryRun`; `TestWrites` (`test_dry_run_*`) | #3709, **discharged** by `test_dry_run_previews_milestone_changes` and `test_dry_run_already_tagged_line_has_reasons` | **Not met:** "with a different version" and the reasons on skipped candidates' lines have no test |
| 2. Candidates | `TestCandidates`; `TestDryRun.test_lists_fix_issues_and_only_reads` | none | **Not met:** keyword in the subject, the `fixes` and `resolves` forms, and the bare `(#N)` exclusion have no test that would fail without them |
| 3. Writes | `TestWrites`; exit 2 by `TestDryRun` | #3710, **discharged** by `test_nothing_shipped_creates_no_release_milestone`, against the wording narrowed by PLAN.md decision 10 | Proven. A closed milestone already titled `vX.(Y+1).0` is not recreated (`test_existing_closed_next_milestone_is_not_recreated`) |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | none | Proven. Reading applied: the comment names and links, the milestone description names only (T03's body gives that text). `test_bump_version_reads_the_file_unchanged` uses a fixture file; the real file was read by the probe above |
| 5. Release workflow | `TestReleaseWorkflow` | none | Proven, by reading the workflow as text. Not run on GitHub |
| 6. Feature tracking | `FeatureTrackingTest`; `SkillStepsTest` | #3711, **discharged** by `SkillStepsTest` (both skills, both copies) and `test_wrapped_status_paragraph_stays_whole` | Proven. `SkillStepsTest` asserts the skill text, not a session following it. No test covers a feature with no `PLAN.md` ("when it exists"); the probe above does |

Reading applied to clause 2, as in the first close: "PLAN.md (or one of its work units)" means the
feature is done when `PLAN.md` is, and work units contribute `github_issue`. A work unit reaching
`done` alone yields nothing.

**No `unittest.skip` survives** in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` (grep above, exit 1).

One unit criterion was met differently from its wording: T06#3 allows existing tests to change
only for the reasons suffix, and T06's note in `PROGRESS.md` records that three older dry-run
tests also needed their expected call lists updated, because the dry run now reads milestones.

## What happened

- T01 needed two attempts. The gate's `feature_oracle` names `tests/test_feature_tracking.py`,
  which only T05 creates; attempt 1 failed on that import, and attempt 2 added a skipped
  placeholder that T05 replaced.
- First broad run, 14:10, red: `test_no_module_is_unclassified` because neither new module was
  classified. Both now sit in the non-judge list of `specfuse/loop/arm_eval.py`.
- Second broad run, 14:27, red: `tests` ran 900.1 s, which matches the 900 s cap. The third run,
  14:40, was green. Why the second was slow is not established.
- The first close was halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it. PLAN.md decision 9 had said the
  feature edits no judge-path surface.
- The first close and the judge both said `not_met`; follow-ups #3709, #3710 and #3711 were
  filed. T06 and T07 each passed on one attempt, and the fourth broad run, 16:47, was green.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`; the judge's figure is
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
| Implementation total | 18.00 | 2.72 | 15% | 8 |
| G1-CLOSE, first run | 5.00 | 1.55 | 31% | 1 |
| Terminal judge, first run | none | 0.39 | - | 1 |
| G1-CLOSE, this run | (same 5.00 line) | not yet recorded | - | in progress |
| Total recorded | 23.00 | 4.66 | 20% so far | |

`PLAN.md`'s `planned_cost_usd: 19.00` predates T06 and T07; the unit lines now add to 23.00. The
broad runs record durations, not dollars. Implementation estimates were about six times actuals.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The two red broad runs are gate-level events, not unit attempts.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0255`, written by the first close with `changelog_fragments add`. T06 and T07
change only behaviour of these same unreleased items, so no fragment was added.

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
  `gh issue edit --milestone` and the `{owner}/{repo}` milestone list. One doubt from reading the
  code: every trailing `(#M)` is queried as a pull request, up to 40 per query, and a failed query
  loses that whole group's closing references (exit 1). If GitHub answers a non-PR number with an
  error, one such subject would do that. See PLAN.md's post-merge checklist, "Read-only live
  check" (reads) and "The first release after merge" (writes). Neither line covers
  `feature_tracking`'s calls.
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its permissions
  suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The first release
  after merge".
- **The generator switch-over.** The generator still runs its own script, and this close did not
  compare the ported rules against it. See PLAN.md's post-merge checklist, "Generator".
- **`/pick-feature` and `/draft-feature` followed in a live session.** `SkillStepsTest` reads the
  text only. No checklist line.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **The red-before half of T02#1, T03#1 and T04#1** was not re-run; no pinned build of the tree
  just before those units was used. All `GATE-01-CRITERIA.md` entries are left as the driver wrote
  them.

## Lessons

Staged in `LEARNINGS-pending.md`.
