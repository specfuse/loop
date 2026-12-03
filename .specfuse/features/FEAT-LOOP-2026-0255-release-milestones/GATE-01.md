---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b"
cost_budget_usd: 28.00
---

# Gate 1 — releases tag their shipped issues; picked features land on the next milestone

## Definition of done

Every clause is proven by a class in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py`, against a temporary git repository and a stub `gh` runner
that records every call. No test reaches GitHub.

1. **Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z --dry-run` finds the
   release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z (#N)`) and the
   previous release commit with a different version, prints one line per candidate issue with
   the reasons it is linked, prints what it would change, and makes no write call.
2. **Candidates.** An issue is a candidate when a first-parent commit in the range links it:
   GitHub's closing reference of the PR named by the subject's trailing `(#M)`; a closing
   keyword (`closes`/`fixes`/`resolves #N`) in subject or body; a `fix(...)` subject's own
   `(#N)` other than the trailing PR number; or the `github_issue` of a feature whose PLAN.md
   (or one of its work units) reached `status: done` in the range and was not already done at
   the previous release, compared by unkeyed feature ID. A bare `(#N)` in any other subject is
   not one. A candidate that is a pull request, still open, closed as other than completed, or
   closed more than an hour after the release commit is skipped with that reason.
3. **Writes.** Without `--dry-run`: the `vX.Y.Z` milestone is created if absent (due at the
   release commit's time); each shipped issue gets one comment linking the release and
   carrying `<!-- specfuse-release: vX.Y.Z -->`, posted before its milestone is set; an issue
   on another release's milestone moves, and its comment names where from; a second run
   makes no write; open issues on the milestone are printed as slipped; the milestone is
   closed; then, if no `vX.Y.Z` milestone is open, `vX.(Y+1).0` is created. Exit 0 when every
   candidate was handled, 1 when a GitHub call failed (each named), 2 on a usage or setup
   error (no such release commit, no previous one, version not `X.Y.Z`).
4. **Per-repository wording.** The comment and milestone description name `release_name` and
   link `release_url` (with `{version}`/`{tag}` filled) from `.specfuse/release.yml`,
   defaulting to the repository name and its GitHub release page; this repository's file sets
   `specfuse-loop` and the PyPI page, and `scripts/bump_version.py` still reads it unchanged.
5. **Release workflow.** `.github/workflows/release.yml` has a job that needs `publish`, has
   `issues: write`, checks out full history, and runs
   `python3 -m specfuse.loop.release_milestone <version>` for the tag's version.
6. **Feature tracking.** `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` reuses the
   tracking issue named by the feature's roadmap detail section (`**Tracking issue.** #N`) or
   creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone (none open: left off,
   said so), writes the line into the detail section, and writes `github_issue: N` into the
   feature's PLAN.md when it exists. With `gh` failing it prints the command and exits 2,
   writing nothing. `/pick-feature` runs it on a pick, and `/draft-feature` writes
   `github_issue:` from the detail section.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: nothing flips a default or a
  severity.
- **Flag-scope table (§3).** None: no behaviour flag.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- No unit runs unsandboxed. A unit wanting live `gh` is an escalation, not a frontmatter edit:
  the live check is post-merge (PLAN.md).

## Reflection notes

<written by the human at review time>
