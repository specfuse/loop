# Follow-ups — FEAT-LOOP-2026-0255, release milestones

All four are proof gaps. Probes and reading show the shipped code behaves as each clause says
(`RETROSPECTIVE.md`, `## Measurements`). Each is closed by tests alone.

### Clause 1 (dry run): all of a candidate's reasons are printed, with no test

**Tracked as #3714.**

**Criterion (verbatim).** "**Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z --dry-run` finds the release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z (#N)`) and the previous release commit with a different version, prints one line per candidate issue with the reasons it is linked, prints what it would change, and makes no write call."

**Evidence.** In a temporary copy, replacing `", ".join(dict.fromkeys(found[number]))` in `shipped_issues` with `found[number][0]` and running `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking`: `OK`, no test fails.

**Re-run condition.** A test with one issue linked in two or more ways asserts the whole line with every reason, and fails under that substitution.

### Clause 2 (candidates): "first-parent" has no test

**Tracked as #3715.**

**Criterion (verbatim).** "**Candidates.** An issue is a candidate when a first-parent commit in the range links it: GitHub's closing reference of the PR named by the subject's trailing `(#M)`; a closing keyword (`closes`/`fixes`/`resolves #N`) in subject or body; a `fix(...)` subject's own `(#N)` other than the trailing PR number; or the `github_issue` of a feature whose PLAN.md (or one of its work units) reached `status: done` in the range and was not already done at the previous release, compared by unkeyed feature ID. A bare `(#N)` in any other subject is not one. A candidate that is a pull request, still open, closed as other than completed, or closed more than an hour after the release commit is skipped with that reason."

**Evidence.** In a temporary copy, removing `"--first-parent",` from the `git log` call in `collect`, and separately from the one in `_history`, then running both test modules: `OK` each time. No test history has a merge commit.

**Re-run condition.** A test with a merged side branch holding a closing keyword and a release commit of another version asserts that the side issue is not a candidate and the side commit is not the previous release; it fails under each substitution.

### Clause 3 (writes): "each named" and slipped "issues" have no test

**Tracked as #3716.**

**Criterion (verbatim).** "**Writes.** Without `--dry-run`: the `vX.Y.Z` milestone is created if absent and at least one issue shipped (due at the release commit's time; a release that shipped nothing creates none); each shipped issue gets one comment linking the release and carrying `<!-- specfuse-release: vX.Y.Z -->`, posted before its milestone is set; an issue on another release's milestone moves, and its comment names where from; a second run makes no write; open issues on the milestone are printed as slipped; the milestone is closed; then, if no `vX.Y.Z` milestone is open, `vX.(Y+1).0` is created. Exit 0 when every candidate was handled, 1 when a GitHub call failed (each named), 2 on a usage or setup error (no such release commit, no previous one, version not `X.Y.Z`)."

**Evidence.** In a temporary copy, `for failure in failures:` in `_report` changed to `for failure in failures[:1]:`: both test modules `OK`. Separately, `if "pull_request" not in issue:` before the `slipped` print changed to `if True:`: `OK`.

**Re-run condition.** A test with two failing calls asserts both `FAILED` lines, and a test with an open pull request on the release milestone asserts it is not printed as slipped; each fails under its substitution.

### Clause 6 (feature tracking): "open" in the milestone choice has no test

**Tracked as #3717.**

**Criterion (verbatim).** "**Feature tracking.** `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` reuses the tracking issue named by the feature's roadmap detail section (`**Tracking issue.** #N`) or creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone (none open: left off, said so), writes the line into the detail section, and writes `github_issue: N` into the feature's PLAN.md when it exists. With `gh` failing it prints the command and exits 2, writing nothing. `/pick-feature` runs it on a pick, and `/draft-feature` writes `github_issue:` from the detail section."

**Evidence.** In a temporary copy, `milestones?state=open&per_page=100` changed to `milestones?state=all&per_page=100` in `feature_tracking._next_milestone`: both test modules `OK`. `StubGh` returns its list whatever the query asks.

**Re-run condition.** A test asserts the recorded milestone-list call asks for `state=open` (or the stub filters closed milestones by the query), and fails under that substitution.
