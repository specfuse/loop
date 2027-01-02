---
id: FEAT-LOOP-2026-0271/G1-CLOSE
type: close
status: done
planned_cost_usd: 5.00
judge_edit_acknowledged:
  paths:
    - .specfuse/rules/close-discipline.md
    - specfuse/loop/cost.py
    - specfuse/loop/data/rules/close-discipline.md
    - specfuse/loop/data/templates/WU.template.md
    - specfuse/loop/loop.py
  reason: "It does not weaken the close"
auto_close_disabled: true
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.38.0
started_at: 2027-01-01T22:41:45.486966+00:00
attempts: 1
verdict: met
duration_seconds: 338.414
cost_settled_through: 2027-01-01T22:48:44.673608+00:00
cost_usd: 1.595815
input_tokens: 100
output_tokens: 35840
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0271: record, for each Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: recovery of a dead process's attempts (clause 1), nothing counted
twice (clause 2), the `usage_partial` marker (clause 3), the close's `## Recorded cost` section (clause
4), docs and rules (clause 5). Obligations: `.specfuse/rules/close-discipline.md`. This close runs under
`light` (PLAN.md decision 10), which drops only the lesson. `GATE-01.md` says how a mutation probe
counts and, in its flag-scope table, which paths the marker and the recovery reach. This feature edits
judge surfaces (`loop.py`, `cost.py`, `.specfuse/rules/close-discipline.md` and the packaged rule and
WU template), so the driver halts before this close for the operator's `judge_edit_acknowledged`.
Never write that field. This close is the first to receive `## Recorded cost`: use it.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, for each clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_unit_cost_oracle.py`. Each row of the flag-scope table
   names the test that asserts it, or says no test asserts it.
2. `## Measurements` checks the invariant on this feature's own `events.jsonl`: for each
   implementation unit, `task_completed.cumulative_cost_usd` against the sum of its `attempt_outcome`
   costs. It records any `usage_partial` attempt in this gate, or that there were none.
3. `## What the loop did NOT verify` names, at minimum: a real killed driver process, a real envelope's
   `modelUsage` shape and decision 3's 2× factor (PLAN.md post-merge checklist), and each limit in
   PLAN.md decision 9 as a known limit, not a defect.
4. The user-visible change (recovered attempts and the new `task_completed` fields, `usage_partial`,
   the close's `## Recorded cost`) has one changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3885.
5. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`; `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests. A gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or a clause with no test class, is `not_met`
with a follow-up naming it. A proof gap where the code is correct is a follow-up only (`GATE-01.md`).
