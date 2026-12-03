---
id: FEAT-LOOP-2026-0255/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
verdict: not_met
judge_edit_acknowledged:
  paths:
    - .github/workflows/release.yml
  reason: "This is the desired solution I am looking for"
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.35.0
started_at: 2026-12-03T16:29:24.453760+00:00
duration_seconds: 220.969
cost_usd: 1.552418
input_tokens: 42
output_tokens: 35073
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0255: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: `specfuse.loop.release_milestone` tags a release's shipped
issues on its milestone (clauses 1–4), `release.yml` runs it (clause 5), and
`specfuse.loop.feature_tracking` gives a picked feature its tracking issue (clause 6).
Obligations: `.specfuse/rules/close-discipline.md`.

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
