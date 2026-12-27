---
id: FEAT-LOOP-2026-0268/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
model: sonnet
effort: high
gate_set: plannext
verdict: met
judge_edit_acknowledged:
  paths:
    - specfuse/loop/answer_refs.py
    - specfuse/loop/arm_eval.py
    - specfuse/loop/lint_plan.py
  reason: "L'ajout de controle n'affaiblit pas l'outil"
driver_version: 0.37.2
started_at: 2026-12-27T12:27:30.726579+00:00
duration_seconds: 620.295
cost_usd: 1.374099
input_tokens: 68
output_tokens: 32403
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0268. For each Definition-of-done clause, record what the gate
proved and by which test, and what it did not reach.

**Context.**
- The clauses in `GATE-01.md`:
  1. scope;
  2. the four fields;
  3. the unreachable orchestrator;
  4. standing references;
  5. re-arm evidence and docs.
- Obligations: `.specfuse/rules/close-discipline.md`.
- `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it. It also
   records that no `unittest.skip` survives in `tests/test_answer_refs.py` or
   `tests/test_answer_refs_docs.py`.
2. Its `## What the loop did NOT verify` names, at minimum, resolution against a real orchestrator
   (the PLAN.md post-merge checklist).
3. The consumer-visible change has a changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3869. The entry covers:
   - the `answer_ref` fields;
   - `judge_disabled_reason`;
   - `failure_evidence`;
   - the lint rule for `INIT-` features.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests. A gap the close finds becomes a follow-up, not a fix
made here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause with no test class asserting it: record it in the retrospective and `FOLLOW-UPS.md`.
