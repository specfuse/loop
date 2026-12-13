---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b"
cost_budget_usd: 40.00
baseline:
  sha: 2053a69c0f485f4d81398d545a1f21a549ac3f8a
  probed_at: 2026-12-03T13:38:26.056246+00:00
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:2db16467c7cfd77466a34aa6ee25ca9ac29f9000:2e29b2f7e073a0cbe290f01d3b397e1cdd10c81c:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:611576c79c776f6c6f39df68954de0a30274f031:646169c76cf6849e89e98680396c82fa940214b2:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:a6194dd4416db5b3268b1bd84d64e82d6d1e2e86:bbd1aea514612d76722a18c7aece7c767cf1a076:beec2690ba4bb389380e1d139db0f708d1d66b4f:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e11e074d7318174b85fc180281911847211b5b11:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f1cfc38b1da61a718b98c09303f6c674f432304f:fa2f4f88657587b6e3b560977858810846b1d366:fd8ea69f620f0292e61e8a5eab2133f4667348a1
  entry_sha: 2053a69c0f485f4d81398d545a1f21a549ac3f8a
  source: attributed:FEAT-LOOP-2026-0255/T01
  failing: []
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:331134c574ef6f250323901803272c24e5d371fc:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:58e15fa93289676157a901961146e7fc36c31335:5b34668cbd3270700b80e318d44c8ed35ed9cb74:7babd2a77aec2bea0cd52484624bc6cd88b740ef:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:9adae330140841b84a09ced90ece21b71a1b065e:9b8bf38cc5edbcae1cde9b9cbcead7d4a4855d96:b851557ec220ffa7bd89af506712089670d73b57:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:e6031a21d6b4ab362e62f6c50b5f9b0062e7fe31:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-13T05:04:56.642387+00:00
  ok: true
  failing: []
---

# Gate 1 — releases tag their shipped issues; picked features land on the next milestone

## Definition of done

Every clause has a test class in `tests/test_release_milestone.py` or
`tests/test_feature_tracking.py` that asserts its behaviour, against a temporary git repository
and a stub `gh` runner that records every call. No test reaches GitHub.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it
in `FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe
or reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

1. **Dry run.** `python3 -m specfuse.loop.release_milestone X.Y.Z --dry-run` finds the
   release commit (`chore(release): X.Y.Z` or `chore(release): <name> X.Y.Z (#N)`) and the
   previous release commit with a different version, prints one line per candidate issue with
   the reasons it is linked, prints what it would change, and makes no write call.
2. **Candidates.** An issue is a candidate when a first-parent commit in the range, other than a
   release commit itself, links it:
   GitHub's closing reference of the PR named by the subject's trailing `(#M)`; a closing
   keyword (`closes`/`fixes`/`resolves #N`) in subject or body; a `fix(...)` subject's own
   `(#N)` other than the trailing PR number; or the `github_issue` of a feature whose PLAN.md
   (or one of its work units) reached `status: done` in the range and was not already done at
   the previous release, compared by unkeyed feature ID. A bare `(#N)` in any other subject is
   not one. A candidate that is a pull request, still open, closed as other than completed, or
   closed more than an hour after the release commit is skipped with that reason.
3. **Writes.** Without `--dry-run`: the `vX.Y.Z` milestone is created if absent and at least one issue shipped
   (due at the release commit's time; a release that shipped nothing creates none); each shipped issue gets one comment linking the release and
   carrying `<!-- specfuse-release: vX.Y.Z -->`, posted before its milestone is set; an issue
   on another release's milestone moves, and its comment names where from; a second run
   makes no write; open issues on the milestone are printed as slipped; the milestone is
   closed; then, if no `vX.Y.Z` milestone is open and no milestone titled `vX.(Y+1).0` exists (a closed one
   is not recreated), `vX.(Y+1).0` is created. Exit 0 when every
   candidate was handled, 1 when a GitHub call failed (each named), 2 on a usage or setup
   error (no such release commit, no previous one, version not `X.Y.Z`).
4. **Per-repository wording.** The comment names `release_name` and links `release_url` (with
   `{version}`/`{tag}` filled) from `.specfuse/release.yml`, and the description of a milestone
   the run creates names `release_name` (a milestone that already exists keeps its own),
   defaulting to the repository name and its GitHub release page; this repository's file sets
   `specfuse-loop` and the PyPI page, and `scripts/bump_version.py` still reads it unchanged.
5. **Release workflow.** `.github/workflows/release.yml` has a job that needs `publish`, has
   `issues: write`, checks out full history, and runs
   `python3 -m specfuse.loop.release_milestone <version>` for the tag's version.
6. **Feature tracking.** `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` reuses the
   tracking issue named by the feature's roadmap detail section (`**Tracking issue.** #N`) or
   creates one, puts it on the lowest-versioned open `vX.Y.Z` milestone among the first 100 open milestones
   GitHub returns (none open: left off,
   said so), writes the line into the detail section, and writes `github_issue: N` into the
   feature's PLAN.md when it exists and has none (an existing `github_issue:` is left as is). With `gh` failing it prints the command and exits 2,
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
