---
id: FEAT-LOOP-2026-0267/G1-CLOSE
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
    - specfuse/loop/loop.py
  reason: "ça n'affaiblit pas ce qui évalue la fonctionnalité"
driver_version: 0.37.2
started_at: 2026-12-27T01:53:22.743080+00:00
duration_seconds: 1580.858
cost_usd: 1.739759
input_tokens: 108
output_tokens: 42170
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0267: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: the outcome and classes (clause 1), not charged and not retried
(2), the brief (3), markers and evidence (4), the broad run, contract docs and config validation
(5). Obligations: `.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe
counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_could_not_run.py` or `tests/test_could_not_run_docs.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a real sandbox refusal on a consumer
   (PLAN.md post-merge checklist).
3. The consumer-visible change — the `could_not_run` outcome, the `sandbox` and `environment`
   classes, `defaults.environment_markers`, and the halt — has a changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3870.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with
a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
