<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0255, sixth close

The first three entries are places where the code differs from the definition of done. The last two
are missing tests only; the code behaves as the clause says.

### Clause 4: the milestone description does not link `release_url`

**Tracked as #3749.**

**Criterion (verbatim).** "**Per-repository wording.** The comment and milestone description name
`release_name` and link `release_url` (with `{version}`/`{tag}` filled) from
`.specfuse/release.yml`, defaulting to the repository name and its GitHub release page; this
repository's file sets `specfuse-loop` and the PyPI page, and `scripts/bump_version.py` still reads
it unchanged."

**Evidence.** With `release_url` configured, a run of `0.2.0` (exit 0) wrote the descriptions
`Issues shipped in gadget 0.2.0.` and `gadget release after 0.2.0.`. An already open `v0.2.0` was
closed with its old description unchanged. `TestWording` asserts the link-less text.

**What you need to decide.** Which is wrong, the code or the sentence. The loop should not choose:
one option changes the definition of done.

- **Narrow the clause** to "the comment names `release_name` and links `release_url`; milestone
  descriptions name `release_name`". For: no new GitHub write; the next milestone is opened before
  its release page exists. Against: narrows the promise after the fact; the released changelog note
  needs a matching correction.
- **Change the code** to add the link when creating `vX.Y.Z` and to update the description of one
  that already exists. For: the clause holds as written. Against: a new write, new tests, another
  close round.

**Recommendation.** Narrow the clause. The comment on each issue already carries the link.

**Re-run condition.** Either the clause reads as the code behaves, or a test asserts the filled URL
in the description of both a newly created and a pre-existing `vX.Y.Z` milestone.

### Clause 3: no next milestone when a closed one already has that title

**Tracked as #3750.**

**Criterion (verbatim).** "then, if no `vX.Y.Z` milestone is open, `vX.(Y+1).0` is created."

**Evidence.** With a closed `v0.3.0` and no open release milestone, a run of `0.2.0` exited 0 and
left no open `vX.Y.Z` milestone. This is deliberate (`next_milestone`: the title cannot be created
twice) and `test_existing_closed_next_milestone_is_not_recreated` asserts it.

**Re-run condition.** The clause states the exception (recommended), or the code reopens the closed
milestone or opens a later one, with a test.

### Clause 6: only the first 100 open milestones are read

**Tracked as #3751.**

**Criterion (verbatim).** "puts it on the lowest-versioned open `vX.Y.Z` milestone (none open: left
off, said so)"

**Evidence.** A stub returning a first page of 100 milestones, with the lowest version on the second
page: one call made, `v2.0.0` chosen instead of `v1.0.0`. This needs more than 100 open milestones.

**Re-run condition.** `feature_tracking` reads every page, with a test; or the clause states the
limit.

### Clause 1: no test with a previous release of a higher version

**Tracked as #3752.**

**Criterion (verbatim).** "finds the release commit (`chore(release): X.Y.Z` or `chore(release):
<name> X.Y.Z (#N)`) and the previous release commit with a different version"

**Evidence.** Replacing "different version" with "lower version" in `release_range` leaves all 132
tests passing. The unmodified code takes `0.3.0` as the previous release of `0.2.1`.

**Re-run condition.** A test with a backport-shaped history fails under that substitution.

### Clause 2: the one-hour limit is not tested with a time-zone offset

**Tracked as #3753.**

**Criterion (verbatim).** "A candidate that is a pull request, still open, closed as other than
completed, or closed more than an hour after the release commit is skipped with that reason."

**Evidence.** Dropping both offsets before the comparison leaves all 132 tests passing. The
unmodified code skips an issue closed 1.5 hours after a `+02:00` release commit.

**Re-run condition.** A test with a release commit at a non-zero offset fails under that
substitution.
