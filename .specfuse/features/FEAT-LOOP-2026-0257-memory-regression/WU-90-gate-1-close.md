---
id: FEAT-LOOP-2026-0257/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
verdict: met
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.37.2
started_at: 2026-12-26T17:29:49.873636+00:00
duration_seconds: 349.575
cost_usd: 1.261593
input_tokens: 78
output_tokens: 34166
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0257: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: the `memory-regression` check dispatches and runs one query
(clause 1), measures pods at equal age (clause 2), picks the releases to compare (clause 3), fires on
both thresholds (clause 4), with the finding shape, skip line, lint and docs of clause 5, and T04's
live parse (clause 6). Obligations: `.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a
mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_memory_regression.py` or
   `tests/test_lint_monitoring_memory_regression.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a finding from a real regressing release
   and the role-instance join on a real consumer (PLAN.md post-merge checklist) and, if T04's
   evidence says the live class was skipped or failed, clause 6.
3. The consumer-visible change — the check type with its keys and the skip line — has one changelog
   entry written with `python3 -m specfuse.loop.changelog_fragments add`, citing #3729.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with
a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
