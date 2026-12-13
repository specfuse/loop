---
id: FEAT-LOOP-2026-0258/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - .specfuse/rules/design-for-diagnosis.md
    - specfuse/loop/data/rules/design-for-diagnosis.md
  reason: "It better reflects the reality"
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.36.0
started_at: 2026-12-13T15:40:44.519722+00:00
duration_seconds: 201.734
cost_usd: 1.393089
input_tokens: 46
output_tokens: 31132
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0258: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: the `heartbeat` check files `failing-schedule`,
`stuck-tick` and `no-recent-success` from the `ScheduleHeartbeat` outcome values (clauses 1–5),
targets take `ingestion_lag` and the lint validates the new keys, with the rule and schema docs
updated (clause 6), and T05 ran the query against a real workspace (clause 7). Obligations:
`.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and
   that no `unittest.skip` survives in `tests/test_heartbeat_outcome.py` or
   `tests/test_lint_monitoring_heartbeat_keys.py`.
2. Its `## What the loop did NOT verify` names, at minimum: findings from real outcome data (no
   generated job's failure or hang was observed; PLAN.md post-merge checklist) and, if T05's
   evidence says the live class was skipped or failed, clause 7.
3. Each consumer-visible change — the three finding classes, the three target keys and the
   rule's optional outcome values — has one changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
