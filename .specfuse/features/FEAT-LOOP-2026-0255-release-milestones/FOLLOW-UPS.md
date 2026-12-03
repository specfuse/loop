# Follow-ups — FEAT-LOOP-2026-0255

### Clause 1: the dry run does not preview milestone changes or give reasons for every candidate

**Tracked as #3709.**

**Criterion.** "**Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z --dry-run` finds the
release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z (#N)`) and the
previous release commit with a different version, prints one line per candidate issue with
the reasons it is linked, prints what it would change, and makes no write call."

**Evidence.** Stub-GitHub probe in a temporary repository (`RETROSPECTIVE.md`, Measurements),
exit 0: the output was `ok #21: already on v0.2.0`, one `would tag` line and the summary. The real
run on the same state also closed `v0.2.0` and created `v0.3.0`. `list_candidates` in
`specfuse/loop/release_milestone.py` makes no milestone read or preview, and `tag_issue` prints
the `ok` line without `reasons`.

**Re-run condition.** A test in `tests/test_release_milestone.py` asserts that `--dry-run` prints
the milestone it would create, close and open next, and that an already-tagged candidate's line
carries its reasons, still with no write call. Or the operator narrows the clause to issue lines.

### Clause 3: a release with nothing shipped creates no vX.Y.Z milestone

**Tracked as #3710.**

**Criterion.** "**Writes.** Without `--dry-run`: the `vX.Y.Z` milestone is created if absent (due at
the release commit's time); each shipped issue gets one comment linking the release and
carrying `<!-- specfuse-release: vX.Y.Z -->`, posted before its milestone is set; an issue
on another release's milestone moves, and its comment names where from; a second run
makes no write; open issues on the milestone are printed as slipped; the milestone is
closed; then, if no `vX.Y.Z` milestone is open, `vX.(Y+1).0` is created. Exit 0 when every
candidate was handled, 1 when a GitHub call failed (each named), 2 on a usage or setup
error (no such release commit, no previous one, version not `X.Y.Z`)."

**Evidence.** Stub-GitHub probe, only candidate still open, exit 0: output `created milestone
v0.3.0`, `0 shipped`; the only milestone afterwards was `v0.3.0`. `apply_release` creates the
milestone only when `milestone is None and shipped`. T03 recorded this as the generator's rule.

**Re-run condition.** Either the clause says the milestone is created only when something shipped,
and a test in `TestWrites` pins that; or the module creates and closes it regardless, with a test.

### Clause 6: the skill steps have no test, and the tracking line can split a status paragraph

**Tracked as #3711.**

**Criterion.** "**Feature tracking.** `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` reuses the
tracking issue named by the feature's roadmap detail section (`**Tracking issue.** #N`) or
creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone (none open: left off,
said so), writes the line into the detail section, and writes `github_issue: N` into the
feature's PLAN.md when it exists. With `gh` failing it prints the command and exits 2,
writing nothing. `/pick-feature` runs it on a pick, and `/draft-feature` writes
`github_issue:` from the detail section."

**Evidence.** The gate requires a test class per clause. `tests/test_feature_tracking.py` holds
only `FeatureTrackingTest`, which reads neither skill; the last sentence was checked by `grep` and
`diff` only. Probe on a copy of this repository's roadmap,
`main(["FEAT-LOOP-2026-0077"])`, exit 0: `**Tracking issue.** #42` was inserted after the first
line of a wrapped `**Status:` paragraph, cutting its sentence in two (6 of 25 sections wrap).

**Re-run condition.** A test class asserts that `pick-feature`'s step 6 names
`specfuse.loop.feature_tracking` and `draft-feature`'s step 6 writes `github_issue:`; and a test
with a wrapped status paragraph shows the tracking line inserted after the whole paragraph.
