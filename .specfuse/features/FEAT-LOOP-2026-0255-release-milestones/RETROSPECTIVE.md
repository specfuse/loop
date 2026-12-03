# Retrospective — FEAT-LOOP-2026-0255, release milestones

## Gate 1

## Verdict

`not_met` (advisory). All 47 tests of the gate's oracle pass. Read against the wording of
`GATE-01.md`, three clauses are not fully delivered or not proven: the dry run does not preview
the milestone changes and gives no reasons for an already-tagged issue (clause 1); a release with
nothing shipped creates no `vX.Y.Z` milestone (clause 3); and no test proves the two skill steps
(clause 6). Each has an entry in `FOLLOW-UPS.md`.

## Measurements

All lines below were run in this close (attempt 1) unless marked otherwise. No git command was
typed; the tests and probes run git themselves, in temporary repositories or read-only on this
checkout. Probe scripts lived under `$TMPDIR`. No source or test file was edited.

carried forward: 0 criteria, re-measured: 20

### feature_oracle: PASS

`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b`: exit 0,
`Ran 47 tests`, `OK`, none reported skipped.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b` | exit 0, `Ran 60 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip" tests/test_release_milestone.py tests/test_feature_tracking.py` | exit 1, no output: no skip survives in either file |
| `diff plugins/specfuse/skills/<s>/SKILL.md .specfuse/skills/<s>/SKILL.md` for `pick-feature`, `draft-feature` | exit 0 each |
| `grep -n "feature_tracking\|github_issue: <N>"` on both `plugins/` skill copies | `pick-feature` line 190, under step 6 (line 168); `draft-feature` line 373, under step 6 (line 365) |
| `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` | first run exit 1: `mktemp: mkdtemp failed ... Operation not permitted` (session sandbox). Re-run with a `mktemp` shim on `PATH` that creates under `$TMPDIR`: exit 0, 27 of 27 `ok` |
| `python3 -S -m specfuse.loop.release_milestone 1.2` (no site-packages, as the CI job has no install step) | exit 2, `version '1.2' is not X.Y.Z`: the module imports from a bare checkout |

The full suite and the other `tier: broad` gates were not run by this session. Quoted from
`events.jsonl`: the driver's third broad run at 14:40 was green (`tests` 605.5 s, `coverage` ok).

### Probe: this repository's real history, 0.35.0, git links only

`release_range("0.35.0", "HEAD")` and `collect()` on this checkout, no GitHub call: range
`33342bf9c..a6c65af12`, 11 trailing PR numbers, linked issues #3638, #3639, #3653, #3656, #3657,
#3661, #3666 (via `FEAT-LOOP-2026-0105 done`), #3668, #3674. That is the seven issues of
PLAN.md's post-merge checklist, plus #3638 (named there) and #3653 (not named there). Neither
extra was checked against GitHub. `wording()` returned `specfuse-loop` and the PyPI template, and
`scripts/bump_version.py`'s `load_release_config` on this repository's file returned
`tag_prefix: v` and 4 version sources.

### Probe: dry run and nothing-shipped release, stub GitHub, temporary repository

Dry run with #21 already tagged on an open `v0.2.0` and #22 untagged, exit 0, no write:

```
ok #21: already on v0.2.0
would tag v0.2.0: #22 issue 22 (9ee33df7d closes it)
v0.2.0: 2 candidate(s), 1 would be tagged
```

The real run on the same state then also printed `closed milestone v0.2.0` and
`created milestone v0.3.0`. The dry run announced neither, and its `ok #21` line carries no
reason.

Real run where the only candidate is still open, exit 0:

```
skip #21: still open (f4c805fdf closes it)
created milestone v0.3.0
v0.2.0: 1 candidate(s), 0 shipped, 0 tagged now
```

Milestones afterwards: only `v0.3.0`. No `v0.2.0` was created.

### Probe: `feature_tracking` on a copy of this repository's roadmap

All 25 detail sections have a `**Status:` line; in 6 the status paragraph continues on the next
line. `main(["FEAT-LOOP-2026-0077"])` with a stub `gh` on a temporary copy: exit 0, and the
tracking line landed inside that paragraph:

```
**Status: planned.** Filed at FEAT-LOOP-2026-0076's gate-2 arming review by operator decision

**Tracking issue.** #42
(open question 2). Not urgent: ...
```

## Definition of done, clause by clause

| Clause | Test class | Result |
|---|---|---|
| 1. Dry run | `TestDryRun` (release commits, setup errors, read-only calls); `TestWrites.test_dry_run_reports_what_is_already_there` | **Not met as written.** Range finding and "no write call" are proven. "Prints what it would change" holds for issues only, and an already-tagged candidate's line has no reasons. No test asserts either |
| 2. Candidates | `TestCandidates` | Proven for the four link sources, the bare `(#N)` exclusion (`TestDryRun`), the unkeyed-ID comparison and every skip reason. Reading applied: "PLAN.md (or one of its work units)" means the feature is done when `PLAN.md` is, and work units contribute `github_issue` (T02's body). A work unit reaching `done` alone yields nothing |
| 3. Writes | `TestWrites` | **Not met as written** for one case: with nothing shipped, no `vX.Y.Z` milestone is created. Order, comment-before-milestone, moves, second run, slipped, close, next minor and exit codes 0 and 1 are proven; exit 2 by `TestDryRun`. T03 recorded the nothing-shipped behaviour as the generator's rule |
| 4. Per-repository wording | `TestWording`; `TestReleaseWorkflow.test_this_repository_wording` | Proven. Reading applied: the comment names and links, the milestone description names only (T03's body gives that text). `test_bump_version_reads_the_file_unchanged` uses a fixture file; the real file was read by the probe above |
| 5. Release workflow | `TestReleaseWorkflow` | Proven, by reading the workflow as text. Not run on GitHub |
| 6. Feature tracking | `FeatureTrackingTest` | **Partly proven.** The helper's behaviour is proven. The last sentence (`/pick-feature` runs it, `/draft-feature` writes `github_issue:`) has no test class; this close checked it by `grep` and `diff` only. The paragraph split above is a defect the fixtures, all with one-line status, do not reach |

## What happened

- T01 needed two attempts. The gate's `feature_oracle` names `tests/test_feature_tracking.py`,
  which only T05 creates; attempt 1 failed on that import, and attempt 2 added a skipped
  placeholder that T05 replaced.
- First broad run, 14:10, red: `test_no_module_is_unclassified` (1 failure of 5462) because
  neither new module was classified. Both now sit in the non-judge list of
  `specfuse/loop/arm_eval.py`. No unit of this gate lists that file in its work.
- Second broad run, 14:27, red: `tests` ran 900.1 s and its log stops mid-run, which matches the
  900 s cap. The reported signature (`#207: surefire ...`) is a passing test's docstring, not a
  failure. The third run, on the same tree, was green. Why the second run was slow is not
  established.
- The close was then halted by `judge_editing_terminal` because T04 edits
  `.github/workflows/release.yml`; the operator acknowledged it. PLAN.md decision 9 had said the
  feature edits no judge-path surface.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`.

| Unit | Planned USD | Actual USD | Actual / planned | Attempts |
|---|---|---|---|---|
| T01 | 3.00 | 0.67 | 22% | 2 (0.33 failed, 0.34 passed) |
| T02 | 3.00 | 0.40 | 13% | 1 |
| T03 | 3.50 | 0.49 | 14% | 1 |
| T04 | 1.50 | 0.29 | 19% | 1 |
| T05 | 3.00 | 0.39 | 13% | 1 |
| Implementation total | 14.00 | 2.25 | 16% | 6 |
| G1-CLOSE | 5.00 | not yet recorded | - | 1, in progress |
| Feature total | 19.00 | 2.25 recorded | 12% so far | |

The terminal judge has no planned line and has not run yet. The three broad runs record durations,
not dollars. Estimates for the implementation units were about six times the actuals.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T01 first | `failed` | `other` | `feature_oracle` could not load `tests.test_feature_tracking`, a module a later unit creates |

The two red broad runs are gate-level events, not unit attempts.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0255`, written by this close with `changelog_fragments add`.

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
  `gh issue edit --milestone` and the `{owner}/{repo}` milestone list. One specific doubt, from
  the code: every trailing `(#M)` is queried as a pull request, up to 40 per query, and a failed
  query loses the whole chunk's closing references (exit 1). If GitHub answers a non-PR number
  with an error, one such subject would do that. See PLAN.md's post-merge checklist, "Read-only
  live check" (it covers reads only) and "The first release after merge" (the writes).
- **Whether the `tag-milestone` job runs green on a real tag**, including whether its declared
  permissions suffice to create milestones and comment. See PLAN.md's post-merge checklist, "The
  first release after merge".
- **The generator switch-over.** The generator still runs its own script, and this close did not
  compare the ported rules against it. See PLAN.md's post-merge checklist, "Generator".
- **`/pick-feature` and `/draft-feature` following their new steps** in a live session. No test
  reads either skill. The post-merge checklist has no line for this; see `FOLLOW-UPS.md`.
- **Backfill of past releases** is out of scope (PLAN.md decision 8) and has no checklist line.
- **The red-before half of T01#1, T02#1, T03#1, T04#1 and T05#1** was not re-run; they stay
  `unverified` in `GATE-01-CRITERIA.md`.

## Lessons

Three lessons are staged in `LEARNINGS-pending.md`.
