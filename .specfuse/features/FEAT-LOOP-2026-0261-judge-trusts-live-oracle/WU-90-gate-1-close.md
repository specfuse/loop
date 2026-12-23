---
id: FEAT-LOOP-2026-0261/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
oracle_env: macos_local
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - produces_driver_helper
    - specfuse/loop/data/templates/GATE.template.md
    - specfuse/loop/judge.py
    - specfuse/loop/lint_plan.py
    - specfuse/loop/loop.py
  reason: "it is expected outcome"
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.37.2
started_at: 2026-12-23T18:45:31.314561+00:00
duration_seconds: 253.693
cost_usd: 1.233325
input_tokens: 80
output_tokens: 27984
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0261: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: a trusted record reaches the judge (clause 1), anything
else is today's prompt (clause 2), verdict handling is unchanged (clause 3), the `judged` event
records it (clause 4), and the gate key is linted and documented (clause 5). Obligations:
`.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in the `tests/test_judge_driver_oracle*.py` modules or
   `tests/test_gate_oracle_env_lint.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a real judge session given a trusted
   record (only the prompt was asserted), and the post-merge check on the #3768 consumer.
3. Each consumer-visible change — the gate `oracle_env` key, the judge taking a passing live
   oracle's record on the exact tree, the `judged` event's new fields, and the lint check — has
   one changelog entry written with `python3 -m specfuse.loop.changelog_fragments add`, citing
   #3768.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
