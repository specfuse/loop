---
feature_id: FEAT-LOOP-2026-0255
title: Release milestones — every shipped issue on its vX.Y.Z milestone, features planned onto the next
slug: release-milestones
branch: feat/FEAT-LOOP-2026-0255-release-milestones
roadmap_goal: Every issue a release shipped sits on that release's vX.Y.Z milestone with a comment linking the release, and the next release's planned features and fixes are visible on its open milestone before it ships — through one shared module both this repository and the generator run.
autonomy_default: auto
status: active
github_issue: 3676
planned_cost_usd: 40.00
---

# Plan: Release milestones

Releases of this repository are not recorded on GitHub milestones, so there is no single view of
what the next release holds or of which issues a past release shipped. The generator does both
today with `scripts/tag-release-issues.py` (407 lines, its own tests): after a release it puts
every issue the release shipped on the `vX.Y.Z` milestone with a comment linking the release,
and its next milestone is opened early and filled ahead of time. Copying that script here would
leave two implementations to drift. This feature ships it once, as a module of this package,
generalised so both repositories run it; this repository's `release.yml` runs it after
publishing, and `/pick-feature` gives each picked feature a tracking issue on the open milestone.

## Decisions (2026-12-03)

The roadmap detail section answered the elicitation questions (goal, user, scope). For every
decision the operator said "taking your recommendations"; each is the drafter's recommendation,
recorded here as an assumption for review.

1. **One module, `specfuse/loop/release_milestone.py`, ported from the generator's script with
   its rules unchanged.** Candidates come from the same four links (GitHub's closing reference
   of the squash-merged PR, a closing keyword, a `fix(...)` subject's own `(#N)`, a feature
   reaching `done` in the range naming it in `github_issue`), with the same eligibility (an
   issue, not a PR; closed as completed; closed no later than an hour after the release
   commit) and the same writes (comment carrying `<!-- specfuse-release: vX.Y.Z -->`, posted
   before the milestone is set; an issue on another release's milestone moves, and its
   comment says from where; open issues on the milestone are named as slipped; the milestone
   is closed). Porting the rules rather than redesigning them keeps the generator's
   switch-over a one-line change.
2. **GitHub through `gh api`, behind an injectable runner**, not the script's `urllib` client:
   this package already talks to GitHub that way (`escalation.py`, `monitor/issues.py`), `gh`
   carries auth in CI and on a workstation, and every test runs against a stub runner.
3. **The release commit is matched by one pattern that fits both repositories:**
   `^chore\(release\): (?:\S+ )?v?(\d+\.\d+\.\d+)\b` — the generator writes
   `chore(release): 0.22.0`, this repository `chore(release): specfuse-loop 0.35.0 (#3678)`.
4. **Per-repository wording lives in `.specfuse/release.yml`**: `release_name` (the product
   named in the comment and the milestone description; default the repository name) and
   `release_url` (a template with `{version}` and `{tag}`; default the GitHub release page).
   This repository sets `release_name: specfuse-loop` and
   `release_url: https://pypi.org/project/specfuse-loop/{version}/` — it has published no
   GitHub release since v0.3.12, and PyPI is where users get it.
5. **After closing `vX.Y.Z`, the next minor milestone `vX.(Y+1).0` is opened if no `vX.Y.Z`
   milestone is open**, so planned work always has a milestone to land on.
6. **`release.yml` runs it in its own job after `publish`**, with `issues: write`. A failure
   there leaves the release published and the job red; a re-run is safe (idempotent).
7. **A feature's tracking issue comes from a helper, `specfuse/loop/feature_tracking.py`**:
   `/pick-feature` runs it on a pick; it reuses a tracking issue the roadmap detail section
   already names (`**Tracking issue.** #N`) or creates one, puts it on the lowest-versioned
   open `vX.Y.Z` milestone, and records it in the detail section; `/draft-feature` copies it
   into `PLAN.md` as `github_issue:`. Without `gh` the helper prints the command it would run
   and the skills carry on.
8. **Out of scope:** switching the generator to the shared module (another repository — a
   post-merge checklist item and a follow-up issue there); backfilling past releases (run the
   module once per past release, oldest first, after merge); live GitHub writes from inside
   the loop (every unit runs against a stub runner; the read-only live check is post-merge).
9. **Autonomy `auto`.** The feature adds modules, a workflow job and skill text; it edits no
   judge-path surface, so the judge writes the terminal verdict from evidence.

10. **First close `not_met`, discharged in the same gate (2026-12-03).** The judge agreed the
   first close fell short on clauses 1, 3 and 6 (follow-ups #3709, #3710, #3711). T06 and T07
   do that work. Clause 3 is narrowed to the generator's rule, which T03 had already ported
   (decision 1): a release that shipped nothing creates no `vX.Y.Z` milestone; an empty,
   closed milestone per such release would be noise. The close then runs again.
11. **Second close `not_met` (2026-12-03): proof gaps, not defects.** The close removed rules
   from a temporary copy of the code one at a time and found some no test caught (#3712, #3713);
   probes showed the code itself correct. T08 adds only tests, each shown to fail under its
   mutation.
12. **Third close `not_met` (2026-12-03): proof gaps again, wider probe.** The close made 90
   substitutions and found 6 uncaught (#3714–#3717), code again correct. Operator chose one more
   round built to converge: T09 closes those and runs its own sweep of at least 60 further
   substitutions over both modules before the close. If the fourth close is still `not_met` for
   proof gaps only, the fallback is merging with the feature `active` and the gaps tracked.

13. **Fourth close `not_met` (2026-12-03), merged with the feature `active` (decision 12's
   fallback); fifth round 2026-12-12.** The close made 113 new substitutions: 22 uncaught and
   contrary to clause wording (#3718, #3719, #3721, #3722, #3723), 14 more it called arguably
   contrary depending on grain, and one undecided point (#3720). Operator: "go", taking the
   drafter's recommendations. T10 adds tests for all 36, test-only, and commits its mutation
   table so the close can compare sets. #3720: clause 2 is narrowed to say what the code and
   WU-01 already do — a release commit's own links are not read (it is the version bump; the
   generator's rule, decision 1) — and T10 adds the test that fails when the skip is removed.

14. **Fifth close `not_met` (2026-12-12): proof gaps again, plus one wording point.** Every
   earlier finding was discharged; new substitutions found four more gaps (#3744–#3747), the code
   correct on each. Each close probes places no earlier one tried, so "every clause is proven"
   read as "no substitution survives" cannot converge. Operator chose "2": T11 closes those four
   gaps; the definition of done now says a proof gap with correct code is a follow-up, not a
   `not_met` (a code defect, an untested clause or a skipped test still is); and clause 6 says
   what the code and WU-05 already do — an existing `github_issue:` in PLAN.md is left as is.

15. **Sixth close `not_met` (2026-12-12): three wording points, code as designed.** T11's gaps
   closed; reading the code, the close found clause wording broader than the code in three places
   (#3749–#3751) and two more proof gaps, now follow-ups under decision 14 (#3752, #3753). Operator:
   "accept" — narrow all three clauses to what the code does and an existing test asserts: the
   milestone description names the release but carries no link (the issue comment does) and an
   existing milestone keeps its description (clause 4); a closed `vX.(Y+1).0` is not recreated
   (clause 3); `feature_tracking` reads the first 100 open milestones (clause 6). No new unit; the
   close runs again.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "milestone" specfuse/ scripts/ .github/workflows/ plugins/specfuse/skills/`
  in this repository, and `ls scripts/ | grep -i release` in the generator.
- **Verdict:** found `scripts/tag-release-issues.py` in the generator (not in this package);
  nothing in this repository sets a milestone. Reusing its rules (decision 1), building the
  module here because the generator's copy is a repository script, not importable.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no enforcement or measurement designed. The module's exit code 1 (a GitHub call failed)
gates nothing but its own CI job.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0255/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0255/T02
        file: WU-02-candidates.md
        depends_on: [FEAT-LOOP-2026-0255/T01]
      - id: FEAT-LOOP-2026-0255/T03
        file: WU-03-writes.md
        depends_on: [FEAT-LOOP-2026-0255/T02]
      - id: FEAT-LOOP-2026-0255/T04
        file: WU-04-release-workflow.md
        depends_on: [FEAT-LOOP-2026-0255/T03]
      - id: FEAT-LOOP-2026-0255/T05
        file: WU-05-feature-tracking.md
        depends_on: [FEAT-LOOP-2026-0255/T01]
      - id: FEAT-LOOP-2026-0255/T06
        file: WU-06-dry-run-preview.md
        depends_on: [FEAT-LOOP-2026-0255/T03]
      - id: FEAT-LOOP-2026-0255/T07
        file: WU-07-tracking-placement.md
        depends_on: [FEAT-LOOP-2026-0255/T05]
      - id: FEAT-LOOP-2026-0255/T08
        file: WU-08-mutation-tests.md
        depends_on: [FEAT-LOOP-2026-0255/T06, FEAT-LOOP-2026-0255/T07]
      - id: FEAT-LOOP-2026-0255/T09
        file: WU-09-mutation-sweep.md
        depends_on: [FEAT-LOOP-2026-0255/T08]
      - id: FEAT-LOOP-2026-0255/T10
        file: WU-10-converge-proof.md
        depends_on: [FEAT-LOOP-2026-0255/T09]
      - id: FEAT-LOOP-2026-0255/T11
        file: WU-11-last-proof-gaps.md
        depends_on: [FEAT-LOOP-2026-0255/T10]
      - id: FEAT-LOOP-2026-0255/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0255/T04, FEAT-LOOP-2026-0255/T11]
```

## Post-merge checklist

- Read-only live check: `python3 -m specfuse.loop.release_milestone 0.35.0 --dry-run` from a
  checkout of `main`. Expected: the seven issues on the closed `v0.35.0` milestone (#3639,
  #3656, #3657, #3661, #3666, #3668, #3674) each listed as already on `v0.35.0` or as
  would-comment, and anything else listed is an issue 0.35.0 did ship (e.g. #3638, closed by
  a merged PR in the range but never put on the milestone) — check each by hand.
- The first release after merge (0.36.0): its `release.yml` milestone job is green, the
  `v0.36.0` milestone is closed, every issue on it carries the release comment, and `v0.37.0`
  is open.
- Generator: open an issue there to replace `scripts/tag-release-issues.py` with
  `python3 -m specfuse.loop.release_milestone` (its `.specfuse/release.yml` sets
  `release_name: specfuse-generator` and the generator-dist release URL), and retire the
  script once a generator release has run through it.

## Notes

- Ceremony: five substantive units, so one gate and one terminal `close`
  (`docs/methodology.md` §6).
- Stubs are the seam, not the system (LEARNINGS `[FEAT-LOOP-2026-0046/G1-CLOSE]`): the
  close names what the stub runner never asked GitHub — whether `gh api` accepts the exact
  GraphQL and PATCH shapes — and the post-merge live check is where it is answered.
