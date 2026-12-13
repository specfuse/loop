<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0255, fifth close

Probe method and full tables: `RETROSPECTIVE.md` § "Mutation probe". Each probe substitutes one
text in a copy of the tree and runs
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b`; "exit 0" below
means all 126 tests passed with the rule broken.

### Clause 1: no test uses a hyphenated release name

**Tracked as #3744.**

**Criterion (verbatim).** "**Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z
--dry-run` finds the release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z
(#N)`) and the previous release commit with a different version, prints one line per candidate
issue with the reasons it is linked, prints what it would change, and makes no write call."

**Evidence.** p01: in `RELEASE_SUBJECT`, `(?:\S+ )?` changed to `(?:\w+ )?`; exit 0. This
repository's release commits are named `specfuse-loop`. The unmodified code finds such a commit.

**Re-run condition.** A test with `chore(release): specfuse-loop X.Y.Z (#N)` commits fails under
p01.

### Clause 3: an existing release milestone with nothing shipped is untested

**Tracked as #3745.**

**Criterion (verbatim).** "**Writes.** Without `--dry-run`: the `vX.Y.Z` milestone is created if
absent and at least one issue shipped (due at the release commit's time; a release that shipped
nothing creates none); each shipped issue gets one comment linking the release and carrying
`<!-- specfuse-release: vX.Y.Z -->`, posted before its milestone is set; an issue on another
release's milestone moves, and its comment names where from; a second run makes no write; open
issues on the milestone are printed as slipped; the milestone is closed; then, if no `vX.Y.Z`
milestone is open, `vX.(Y+1).0` is created. Exit 0 when every candidate was handled, 1 when a
GitHub call failed (each named), 2 on a usage or setup error (no such release commit, no previous
one, version not `X.Y.Z`)."

**Evidence.** p30: `if milestone is not None:` changed to `if milestone is not None and shipped:`;
p31: `if needs_close(milestone):` gains `and shipped`; p33: it gains `and tagged`. Each exit 0.
The unmodified code lists the slipped issue and closes the milestone.

**Re-run condition.** A test with an open `vX.Y.Z` milestone, one open issue on it and nothing
shipped asserts the slipped line and the close, and fails under p30, p31 and p33.

### Clause 4: a file setting only `release_name` is untested

**Tracked as #3746.**

**Criterion (verbatim).** "**Per-repository wording.** The comment and milestone description name
`release_name` and link `release_url` (with `{version}`/`{tag}` filled) from
`.specfuse/release.yml`, defaulting to the repository name and its GitHub release page; this
repository's file sets `specfuse-loop` and the PyPI page, and `scripts/bump_version.py` still
reads it unchanged."

**Evidence.** p50: the default URL is dropped when `release_name` is set; p51: `release_name` is
ignored unless `release_url` is set. Each exit 0. The unmodified code treats the keys
independently.

**Re-run condition.** A test whose `release.yml` sets only `release_name` asserts that name and the
GitHub release URL in the comment, and fails under p50 and p51.

### Clause 6: major-version ordering, the none-open writes, and an existing `github_issue`

**Tracked as #3747.**

**Criterion (verbatim).** "**Feature tracking.** `python3 -m specfuse.loop.feature_tracking
<FEAT-ID>` reuses the tracking issue named by the feature's roadmap detail section
(`**Tracking issue.** #N`) or creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone
(none open: left off, said so), writes the line into the detail section, and writes
`github_issue: N` into the feature's PLAN.md when it exists. With `gh` failing it prints the
command and exits 2, writing nothing. `/pick-feature` runs it on a pick, and `/draft-feature`
writes `github_issue:` from the detail section."

**Evidence.** p70: `min(versions)` orders by minor and patch only; p71: the roadmap line is written
only when a milestone is open; p72: `PLAN.md` is written only when a milestone is open. Each exit
0. The unmodified code behaves as the clause says on all three. Separately, with
`github_issue: 3` already in `PLAN.md` and no tracking line, the unmodified code creates issue 42,
writes it to the roadmap and leaves `PLAN.md` at 3; WU-05 asks for exactly that, the clause does
not say it.

**Re-run condition.** A test with open `v1.0.0` and `v0.36.0` milestones fails under p70; a test
with no open milestone asserts both writes and fails under p71 and p72; and the operator either
narrows clause 6 to "when it exists and has none" with a test pinning that, or has the helper
overwrite, with a test.
