---
id: FEAT-LOOP-2026-0264/G1-CLOSE
type: close
status: done
attempts: 1
verdict: met
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - specfuse/loop/arm_eval.py
    - specfuse/loop/rearm.py
  reason: "nothing loosens what grades a feature"
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.38.0
started_at: 2026-12-29T03:18:03.706160+00:00
duration_seconds: 336.186
cost_usd: 1.477623
input_tokens: 84
output_tokens: 33691
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0264: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: the re-arm write and id resolution (clause 1), refusals and
dry run (clause 2), close verdict, gate reopen and lint (clause 3), unsandboxed, multi-line and
optional fields (clause 4), the skill and docs (clause 5), and the additive guarantee (clause 6).
PLAN.md records five assumptions where the code contradicted a decision (A1–A5). Obligations:
`.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_rearm_*.py`.
2. Its `## What the loop did NOT verify` names, at minimum: `specfuse rearm` through the umbrella's
   dispatch (PLAN.md A1, post-merge checklist) and a real halted unit re-armed through
   `/unblock-wu` and dispatched by the driver.
3. The consumer-visible change (the command, its flags and refusals, and the skill calling it) has
   one changelog entry written with `python3 -m specfuse.loop.changelog_fragments add`, citing
   #3837.
4. `FOLLOW-UPS.md` names the `finalize_fix_unit_insertion` history re-render (PLAN.md decision 8)
   as a follow-up to file.
5. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`; `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with
a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
