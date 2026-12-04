# Follow-ups — FEAT-LOOP-2026-0255, gate 1, fourth close

Substitution tables and probe results are in `RETROSPECTIVE.md` § "Mutation probe".

### Clause 1: dry run — the command and its preview are not fully proven

**Tracked as #3718.**

**Criterion (verbatim):** "**Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z --dry-run` finds the
release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z (#N)`) and the
previous release commit with a different version, prints one line per candidate issue with
the reasons it is linked, prints what it would change, and makes no write call."

**Evidence:** `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` in a
temporary copy still passes with each of: the `__main__` block deleted; the preview printing
"would close" for a closed milestone; the preview ignoring existing milestones; the preview
counting candidates instead of shipped issues. The unmodified code behaves as the clause says.

**Re-run condition:** a test fails under each of those four substitutions.

### Clause 2: candidates — qualifiers with no failing test

**Tracked as #3719.**

**Criterion (verbatim):** "**Candidates.** An issue is a candidate when a first-parent commit in the range links it:
GitHub's closing reference of the PR named by the subject's trailing `(#M)`; a closing
keyword (`closes`/`fixes`/`resolves #N`) in subject or body; a `fix(...)` subject's own
`(#N)` other than the trailing PR number; or the `github_issue` of a feature whose PLAN.md
(or one of its work units) reached `status: done` in the range and was not already done at
the previous release, compared by unkeyed feature ID. A bare `(#N)` in any other subject is
not one. A candidate that is a pull request, still open, closed as other than completed, or
closed more than an hour after the release commit is skipped with that reason."

**Evidence:** the same two test modules still pass with each of: `FIX_SUBJECT` as `^fix`;
`FIX_SUBJECT` without the colon; unparenthesised `#N` accepted in a fix subject; any status but
`active` counted as done; any `.md` read as a plan; any `.md` beside the plan read as a work unit;
plans read at `HEAD`; work units read at `HEAD`; release time taken from the search start; release
time taken from the previous release commit. Probes show the unmodified code behaves as the clause
says (the last by reading).

**Re-run condition:** a test fails under each of those ten substitutions.

### Clause 2: links on a release commit itself are never read — decide wording or behaviour

**Tracked as #3720.**

**Criterion (verbatim):** "An issue is a candidate when a first-parent commit in the range links it"

**Evidence:** probe on unmodified code: a release commit `chore(release): 0.2.0 (#41)` with
`closes #5` in its body gives `0 candidate(s)` and no GraphQL query. `collect` skips every commit
matching `RELEASE_SUBJECT`, as WU-01 asks. Removing the skip fails no test.

**Re-run condition:** either the operator narrows clause 2 to exclude release commits and a test
fails when the skip is removed, or the code reads their links and a test proves it.

### Clause 3: writes — the command's exit status and the next milestone's major

**Tracked as #3721.**

**Criterion (verbatim):** "then, if no `vX.Y.Z` milestone is open, `vX.(Y+1).0` is created. Exit 0 when every
candidate was handled, 1 when a GitHub call failed (each named), 2 on a usage or setup
error (no such release commit, no previous one, version not `X.Y.Z`)."

**Evidence:** the two test modules still pass with `sys.exit(main())` replaced by `main()`, and
with the next milestone built as `v0.(Y+1).0` (every fixture release has major 0). A probe of
`1.3.0` on unmodified code previews `v1.4.0`.

**Re-run condition:** a test runs the module as `python3 -m` and asserts a non-zero exit status,
and a release with a non-zero major asserts its next milestone.

### Clause 4: per-repository wording — `release_url` set on its own

**Tracked as #3722.**

**Criterion (verbatim):** "The comment and milestone description name `release_name` and
link `release_url` (with `{version}`/`{tag}` filled) from `.specfuse/release.yml`,
defaulting to the repository name and its GitHub release page"

**Evidence:** the two test modules still pass when `release_url` is ignored unless `release_name`
is also set. A probe with only `release_url` on unmodified code uses it.

**Re-run condition:** a test setting only `release_url` fails under that substitution.

### Clause 6: feature tracking — the command, the section and the plan chosen

**Tracked as #3723.**

**Criterion (verbatim):** "**Feature tracking.** `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` reuses the
tracking issue named by the feature's roadmap detail section (`**Tracking issue.** #N`) or
creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone (none open: left off,
said so), writes the line into the detail section, and writes `github_issue: N` into the
feature's PLAN.md when it exists."

**Evidence:** the two test modules still pass with each of: the `__main__` block deleted;
`sys.exit(main())` replaced by `main()`; the section read from the top of the roadmap;
`github_issue` written into every feature's plan; written into the first plan found. In the
fixture the target is the first section and the only feature folder. Probes on unmodified code
choose the right section and plan.

**Re-run condition:** a fixture with an earlier section (carrying its own tracking line) and an
earlier feature folder, plus a `python3 -m` run asserting exit status, fails under each of those
five substitutions.
