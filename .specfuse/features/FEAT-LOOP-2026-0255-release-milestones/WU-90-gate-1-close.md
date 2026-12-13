---
id: FEAT-LOOP-2026-0255/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - .github/workflows/release.yml
  reason: "This is the desired solution I am looking for"
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.36.0
started_at: 2026-12-13T05:04:57.845376+00:00
verdict: met
duration_seconds: 713.664
cost_usd: 1.486837
input_tokens: 50
output_tokens: 35213
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0255: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: `specfuse.loop.release_milestone` tags a release's shipped
issues on its milestone (clauses 1–4), `release.yml` runs it (clause 5), and
`specfuse.loop.feature_tracking` gives a picked feature its tracking issue (clause 6).
Obligations: `.specfuse/rules/close-discipline.md`.

**Seventh close.** The sixth close was `not_met` on three places where clause wording was
broader than the code (#3749–#3751); the operator narrowed clauses 3, 4 and 6 to what the code
does (PLAN.md decision 15). Its two proof gaps (#3752, #3753) are follow-ups under the rule in
`GATE-01.md`. Check the narrowed clauses against the code and their tests first. The sixth close's
`FOLLOW-UPS.md` was removed at re-arm.

**Sixth close.** The fifth close was `not_met` for proof gaps (#3744–#3747) and one clause-6
wording point (PLAN.md decision 14). T11 added those tests. `GATE-01.md` now says how a mutation
probe counts: a surviving substitution where the unmodified code behaves as the clause says is a
proof gap for `FOLLOW-UPS.md`, not a reason for `not_met`; a code defect, a clause with no test
class, or a skipped test still is. Re-run the fifth close's rows first. The fifth close's
`FOLLOW-UPS.md` was removed at re-arm.

**Fifth close.** The fourth close was `not_met` for proof gaps (#3718, #3719, #3721–#3723) and
one wording point (#3720); the feature merged `active` (PLAN.md decision 13). Clause 2 is now
narrowed to exclude a release commit's own links. T10 added tests for the fourth close's 22
uncaught rows and its 14 grain rows, and committed its mutation table as `MUTATIONS-T10.md` in
this folder. Re-run the fourth close's uncaught rows first, then probe. A substitution in a new
category is in scope; one that only re-words a caught row is not a new gap. The fourth close's
`FOLLOW-UPS.md` was removed at re-arm.

**Fourth close.** The third close was `not_met` for proof gaps only (#3714–#3717; PLAN.md
decision 12). T09 added those tests and swept at least 60 further substitutions; its RESULT
notes in `events.jsonl` carry the table. Re-run the mutation probe, and say in the retrospective
which substitutions are new beyond the third close's 90 and T09's set. The third close's
`FOLLOW-UPS.md` was removed at re-arm.

**Third close.** The second close also recorded `not_met`, for proof gaps only (#3712, #3713;
PLAN.md decision 11); T08 added the tests, each shown to fail under its mutation. The second
close's `FOLLOW-UPS.md` was removed at re-arm, as below.

**Second close.** The first close recorded `not_met`, with the judge agreeing, on clauses 1, 3 and
6 (issues #3709, #3710, #3711). T06 and T07 did that work, and clause 3 was narrowed to the
generator's rule (PLAN.md decision 10). Rewrite `RETROSPECTIVE.md` for the gate as it now
stands, saying per clause whether the first close's finding is discharged and by which test.
The first close's `FOLLOW-UPS.md` was removed when the close was re-armed; its entries live on in
those three issues. Write a new one only if a clause is still not met.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and
   that no `unittest.skip` survives in `tests/test_release_milestone.py` or
   `tests/test_feature_tracking.py`.
2. Its `## What the loop did NOT verify` names, at minimum: whether `gh api` accepts the exact
   GraphQL, POST and PATCH argument shapes the stub runner recorded (no unit called GitHub);
   whether the `tag-milestone` job runs green on a real tag; and the generator switch-over.
   Each points at PLAN.md's post-merge checklist.
3. Each consumer-visible change (the `release_milestone` module and its `.specfuse/release.yml`
   keys, the `tag-milestone` job, `feature_tracking` and the two skills' new steps) is recorded
   with `python3 -m specfuse.loop.changelog_fragments add`, tracing to `FEAT-LOOP-2026-0255`.
4. A `## Cost analysis` section reconciles each unit against its `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Source and test files. Permitted closing surfaces: `RETROSPECTIVE.md`,
`LEARNINGS-pending.md`, `FOLLOW-UPS.md`, `changelog.d/`.

**Verification.** `specfuse lint --closing`, plus the `doc` gates in
`.specfuse/verification.yml`.

**Escalation triggers.** A clause no test proves, or a skip still present: record `not_met`
with a follow-up rather than writing around it.
