---
id: FEAT-LOOP-2026-0272/G1-CLOSE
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
    - .specfuse/rules/close-discipline.md
    - specfuse/loop/arm_eval.py
    - specfuse/loop/close_profile.py
    - specfuse/loop/closing_requirements.py
    - specfuse/loop/data/rules/close-discipline.md
    - specfuse/loop/lint_closing.py
    - specfuse/loop/lint_plan.py
    - specfuse/loop/loop.py
  reason: "This is the expected behavior to support a 'light' close. If issues are found later, they will be tracked separately"
driver_version: 0.38.0
started_at: 2026-12-29T12:15:05.731089+00:00
duration_seconds: 1430.967
cost_usd: 2.368017
input_tokens: 128
output_tokens: 65739
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0272: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: the key and its resolution (clause 1), `full` unchanged
(clause 2), what `light` requires (clause 3), one resolver for every reader (clause 4), the
planned-versus-shipped check (clause 5), the adopted `plan-next` auto-close (clause 6), and the
rule, skills and scaffold (clause 7). Obligations: `.specfuse/rules/close-discipline.md`; this close
runs under `full` (PLAN.md Notes). `GATE-01.md` says how a mutation probe counts, and its flag-scope
table lists the paths that read the profile and those that do not. This feature edits judge
surfaces, so the driver halts before this close for the operator's `judge_edit_acknowledged`: never
write that field, nor `contract_changes_acknowledged`.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that no
   `unittest.skip` survives in `tests/test_close_profile_*.py`. Each "yes" row of the flag-scope
   table names the test that asserts it.
2. Its `## What the loop did NOT verify` names, at minimum: a real adopted close on a consumer
   repository, the orchestrator's merge watcher reading that close, and a real halt and resume on
   an unplanned change (PLAN.md post-merge checklist).
3. The consumer-visible change — the `close_profile` key, the `light` profile, the `close_profile`
   CLI, close-p and its halt, the adopted `plan-next` auto-close — has one changelog entry written
   with `python3 -m specfuse.loop.changelog_fragments add`, citing #3936.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with a
follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
