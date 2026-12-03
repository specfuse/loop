---
id: FEAT-LOOP-2026-0255/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/release_milestone.py
  - tests/test_release_milestone.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T13:49:55.433109+00:00
duration_seconds: 85.805
cost_usd: 0.404156
input_tokens: 20
output_tokens: 10323
---

# T02 — every candidate source and the eligibility rule

**Objective.** Turn Definition-of-done clause 2 green: the three remaining candidate sources and
the skip rules, ported from the generator's script.

**Context.** `FEAT-LOOP-2026-0255/T02`; PLAN.md decision 1; GATE-01.md clause 2. Extends
`specfuse/loop/release_milestone.py` (T01). Port from the
generator's `scripts/tag-release-issues.py`: `collect()` (closing keywords, done features'
`github_issue` with the unkeyed-ID comparison against the previous release), `closing_issues()`
(one GraphQL query per 40 PR numbers, `closingIssuesReferences(first: 50)`) and `eligible()`
(`CLOSE_SLACK` of one hour). Feature IDs may be keyed (`FEAT-LOOP-2026-0255`): compare them
unkeyed, as the generator does, so a re-key commit does not read as features shipping.

- GraphQL through the runner as `gh api graphql -f query=…`.
- A feature counts when its `PLAN.md` at the release commit says `status: done`, and its
  unkeyed ID was not `done` in any `PLAN.md` at the previous release; its `github_issue:` and
  every `WU-*.md`'s `github_issue:` in its folder at the release commit are candidates.
- Remove the `TestCandidates` skip.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_release_milestone.TestCandidates -b` fails on HEAD (skipped
   or failing) and passes after.
2. `TestCandidates` asserts each source yields its issue with its reason: a PR closing #21 per
   the stub GraphQL response; `closes #22` in a commit body; a feature folder whose PLAN.md
   flips to `done` in range with `github_issue: 23`; and that a PLAN.md already `done` at the
   previous release under a differently-keyed ID yields nothing.
3. `TestCandidates` asserts a candidate that is a pull request, still open, closed as
   `not_planned`, or closed 61 minutes after the release commit is printed as `skip #N:
   <reason>` and not listed as shipped, and one closed 59 minutes after is listed.
4. `python3 -m unittest tests.test_release_milestone -b` passes.

**Do not touch.** Writes (T03): this unit still makes read calls only. The driver, workflows,
skills, `.specfuse/release.yml`.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If `gh api graphql` cannot carry the multi-alias query the generator
sends as one `-f query=` argument, block with the exact argv rather than switching to one call
per PR.
