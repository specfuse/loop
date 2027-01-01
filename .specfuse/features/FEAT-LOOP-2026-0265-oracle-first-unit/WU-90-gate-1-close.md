---
id: FEAT-LOOP-2026-0265/G1-CLOSE
type: close
status: done
planned_cost_usd: 5.00
auto_close_disabled: true
model: sonnet
effort: high
judge_edit_acknowledged:
  paths:
    - .specfuse/rules/planning-discipline.md
    - specfuse/loop/arm_eval.py
    - specfuse/loop/data/rules/planning-discipline.md
    - specfuse/loop/data/templates/GATE.template.md
    - specfuse/loop/lint_plan.py
    - specfuse/loop/oracle_reach.py
  reason: "It prevents the driver for running for nothing"
gate_set: plannext
verdict: met
driver_version: 0.38.0
started_at: 2027-01-01T14:52:18.629083+00:00
attempts: 1
duration_seconds: 203.469
cost_usd: 1.136633
input_tokens: 60
output_tokens: 23821
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0265: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: the finding (clause 1), dispatch order and formats (clause 2),
the Python source scan (clause 3), `--arming` and the auto-arm veto (clause 4), docs and rules
(clause 5). Obligations: `.specfuse/rules/close-discipline.md`; this close runs under `light`
(PLAN.md decision 20), which drops only the lesson. `GATE-01.md` says how a mutation probe counts
and, in its flag-scope table, which paths report a finding at which severity. This feature edits
judge surfaces (`lint_plan.py`, `arm_eval.py`, the new `oracle_reach.py` in `JUDGE_MODULES`,
`.specfuse/rules/planning-discipline.md`, the GATE template and their packaged copies), so the driver
halts before this close for the operator's `judge_edit_acknowledged`: never write that field.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that no
   `unittest.skip` survives in `tests/test_oracle_reach*.py`. Each row of the flag-scope table names
   the test that asserts it, or says it is asserted by no test.
2. `## Measurements` re-runs T04's probe (`python3 -m specfuse.loop.lint_plan <folder>` over every
   folder under `.specfuse/features/`) and records the folder count and each oracle-reach line,
   definite or probable, with whether it is a real defect; and records that
   `python3 -m specfuse.loop.lint_plan --arming .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit`
   exits 0.
3. `## What the loop did NOT verify` names, at minimum: a real `/arm-gate` run with `--arming` on a
   later feature, a real `auto` arm withheld by a definite finding (PLAN.md post-merge checklist),
   and each limit in PLAN.md decision 23 as a known limit, not a defect.
4. The user-visible change (`specfuse lint`'s oracle-reach WARN, `--arming`, the auto-arm veto on a
   definite finding) has one changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3839.
5. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`; `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with a
follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
