---
id: FEAT-LOOP-2026-0223/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - specfuse/loop/agent_policy.py
  reason: "it is expected outcome"
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.37.2
started_at: 2026-12-23T02:30:56.800761+00:00
duration_seconds: 328.891
cost_usd: 1.521353
input_tokens: 76
output_tokens: 37995
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0223: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: an agent run can be capped in dollars (clause 1) on each
session's `total_cost_usd` as every session-running provider reports it (clause 2), the token cap
unchanged (clause 3), the summary and budgets line reporting it (clause 4), the policy validating
it with a migration path (clause 5), and the policy tooling proposing and reviewing it (clause 6).
Obligations: `.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_cost_cap.py`, `tests/test_cost_cap_providers.py`,
   `tests/test_cost_cap_validation.py` or `tests/test_cost_cap_proposals.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a real `specfuse-agent` run stopping on
   the dollar cap with real sessions (PLAN.md post-merge checklist).
3. Each consumer-visible change — the `budgets.max_cost_usd_per_run` key and `--max-cost-usd` flag,
   the `cost spent:` summary line, the relaxed requirement that either cap satisfies the budgets
   block, and the new proposal and review entry — has one changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3730.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
