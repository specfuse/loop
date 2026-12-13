### T01#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestDryRun -b` fails on HEAD (the module
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T01#2

- **criterion:** `TestDryRun` asserts, from the stub runner's recorded calls and the printed output: both
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T01#3

- **criterion:** `TestDryRun` asserts exit 2 with a one-line message on stderr for: version `1.2`, no release
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T02#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestCandidates -b` fails on HEAD (skipped
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T02#2

- **criterion:** `TestCandidates` asserts each source yields its issue with its reason: a PR closing #21 per
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T02#3

- **criterion:** `TestCandidates` asserts a candidate that is a pull request, still open, closed as
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T02#4

- **criterion:** `python3 -m unittest tests.test_release_milestone -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T03#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestWrites tests.test_release_milestone.TestWording -b`
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#2

- **criterion:** `TestWrites` asserts, from the recorded calls, in order: milestone created when absent; for
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T03#3

- **criterion:** `TestWrites` asserts exit 1 with each failure named when the stub fails one issue's comment
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T03#4

- **criterion:** `TestWording` asserts the comment names `release_name` and links `release_url` with
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py
- **invalidated_by:** specfuse/loop/release_milestone.py

### T04#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestReleaseWorkflow -b` fails on HEAD and
- **state:** `unverified`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py

### T04#2

- **criterion:** `TestReleaseWorkflow` parses `.github/workflows/release.yml` with
- **state:** `unverified`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py
- **invalidated_by:** tests/test_release_milestone.py

### T04#3

- **criterion:** `TestReleaseWorkflow` asserts this repository's `.specfuse/release.yml` yields
- **state:** `unverified`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py
- **invalidated_by:** tests/test_release_milestone.py

### T04#4

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b`
- **state:** `unverified`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py
- **invalidated_by:** tests/test_release_milestone.py

### T05#1

- **criterion:** `python3 -m unittest tests.test_feature_tracking -b` fails on HEAD (the module does not
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md

### T05#2

- **criterion:** `tests/test_feature_tracking.py` asserts, against a temporary roadmap, feature folder and a
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md
- **invalidated_by:** specfuse/loop/feature_tracking.py

### T05#3

- **criterion:** `diff plugins/specfuse/skills/pick-feature/SKILL.md .specfuse/skills/pick-feature/SKILL.md`
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md
- **invalidated_by:** specfuse/loop/feature_tracking.py

### T05#4

- **criterion:** `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md
- **invalidated_by:** specfuse/loop/feature_tracking.py

### T06#1

- **criterion:** New tests fail on HEAD and pass after: in `TestWrites`,
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T06#2

- **criterion:** `TestWrites.test_nothing_shipped_creates_no_release_milestone` asserts that when every
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T06#3

- **criterion:** `test_dry_run_reports_what_is_already_there` and every other existing test still pass
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T06#4

- **criterion:** `python3 -m unittest tests.test_release_milestone -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T07#1

- **criterion:** New test `FeatureTrackingTest.test_wrapped_status_paragraph_stays_whole` fails on HEAD and
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py

### T07#2

- **criterion:** New class `SkillStepsTest` in `tests/test_feature_tracking.py` asserts, reading both copies
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py

### T07#3

- **criterion:** Every existing `FeatureTrackingTest` test still passes.
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py

### T07#4

- **criterion:** `python3 -m unittest tests.test_feature_tracking -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py

### T08#1

- **criterion:** `TestDryRun`: a history with two release commits of the same version before the one being
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#2

- **criterion:** `TestDryRun` or `TestCandidates`: asserts a whole `skip #N: <why> (<reasons>)` line. Mutation:
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#3

- **criterion:** `TestCandidates`: a closing keyword in a commit **subject** (not body) links its issue.
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#4

- **criterion:** `TestCandidates`: `fixes #N` and `resolves #N` (and `fixed`/`resolved`) each link their issue.
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#5

- **criterion:** `TestCandidates`: a non-`fix` subject such as `feat: x (#7) (#12)` does not link #7.
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#6

- **criterion:** `TestCandidates`: a `fix(...)` subject with no trailing PR number links the issue it names,
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#7

- **criterion:** `FeatureTrackingTest`: a feature with no folder (no `PLAN.md`) gets its tracking line and no
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T08#8

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#1

- **criterion:** **#3714:** a test with one issue linked in two or more ways asserts its whole line with every
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#2

- **criterion:** **#3715:** a test history with a merged side branch carrying `closes #N` and a
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#3

- **criterion:** **#3716:** a test with two failing GitHub calls asserts both `FAILED` lines and exit 1 (fails
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#4

- **criterion:** **#3717:** a test asserts the milestone list `feature_tracking` asks for is `state=open`, or the
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#5

- **criterion:** **Sweep.** After 1–4, make your own pass over both modules: for every sentence of clauses 1–6
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#6

- **criterion:** Final row count in the RESULT table: every clause-breaking substitution caught.
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T09#7

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T10#1

- **criterion:** **#3718 (clause 1).** Fails under each of: the `if __name__ == "__main__"` block of
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#2

- **criterion:** **#3719 (clause 2).** Fails under each of: `FIX_SUBJECT` as `^fix`; `FIX_SUBJECT` with no colon;
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#3

- **criterion:** **#3720 (clause 2).** A release commit `chore(release): 0.2.0 (#41)` with `closes #5` in its
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#4

- **criterion:** **#3721 (clause 3).** A test runs `python3 -m specfuse.loop.release_milestone` as a subprocess
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#5

- **criterion:** **#3722 (clause 4).** A `.specfuse/release.yml` setting only `release_url` asserts that URL in
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#6

- **criterion:** **#3723 (clause 6).** A fixture with an earlier roadmap section carrying its own
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#7

- **criterion:** **Grain rows (14).** Fails under each of: a failed git command, and an unreadable origin,
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#8

- **criterion:** **Table.** Commit `MUTATIONS-T10.md` in the feature folder: one row per substitution run
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T10#9

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py, .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md

### T11#1

- **criterion:** **#3744 (clause 1).** A history whose release commits read
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T11#2

- **criterion:** **#3745 (clause 3).** With an open `vX.Y.Z` milestone holding one open issue and nothing
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T11#3

- **criterion:** **#3746 (clause 4).** A `.specfuse/release.yml` setting only `release_name` puts that name and
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T11#4

- **criterion:** **#3747 (clause 6).** Open `v1.0.0` and `v0.36.0` milestones put the issue on `v0.36.0`; fails
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T11#5

- **criterion:** The unit's RESULT notes list each substitution and the test that newly fails under it.
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py

### T11#6

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
- **state:** `unverified`
- **covers:** tests/test_release_milestone.py, tests/test_feature_tracking.py
