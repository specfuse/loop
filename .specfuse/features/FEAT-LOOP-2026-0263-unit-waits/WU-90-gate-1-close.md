---
id: FEAT-LOOP-2026-0263/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - specfuse/loop/data/schemas/driver-event.schema.json
    - specfuse/loop/data/templates/WU.template.md
    - specfuse/loop/lint_plan.py
    - specfuse/loop/loop.py
    - specfuse/loop/stop_rules.py
  reason: "Accepted, it is required to support the new 'waiting' functionality"
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.37.2
verdict: met
started_at: 2026-12-26T20:07:50.885550+00:00
duration_seconds: 1931.304
cost_usd: 1.886238
input_tokens: 108
output_tokens: 57003
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0263: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: parking and resuming on time (clause 1), named checks (2),
sleep or exit (3), giving up (4), the deciders (5), reporting (6), lint and docs (7). Obligations:
`.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_unit_waits.py`, `tests/test_unit_waits_deciders.py`,
   `tests/test_unit_waits_reporting.py`, `tests/test_lint_unit_waits.py` or
   `tests/test_unit_waits_docs.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a real wait over wall-clock time and a
   coordinator (Herdr) reading the new fields (PLAN.md post-merge checklist).
3. Each consumer-visible change — `waits:`, `wait_checks:`, the `waiting` status, return code 4 and
   `--wait-limit`, the STATUS.json fields and events — has a changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with
a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
