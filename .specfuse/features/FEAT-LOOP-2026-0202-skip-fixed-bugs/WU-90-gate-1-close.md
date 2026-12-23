---
id: FEAT-LOOP-2026-0202/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - specfuse/loop/agent_policy.py
  reason: "it is expected outcome"
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.37.2
started_at: 2026-12-23T03:50:13.205483+00:00
duration_seconds: 128.171
cost_usd: 0.850452
input_tokens: 56
output_tokens: 18396
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0202: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: a bug with a merged fix since its triage starts no session and
escalates once (clauses 1–3), `rules.bugs.skip_labels` keeps fixed-awaiting-verification issues out
of the lane, triage and the summary (clause 4), documented (clause 5). Obligations:
`.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_bug_lane_skip_fixed.py` or
   `tests/test_bug_lane_skip_labels.py`.
2. Its `## What the loop did NOT verify` names, at minimum: the real GitHub timeline shape (every
   test uses a stub; PLAN.md post-merge checklist).
3. Each consumer-visible change — the merged-fix skip with its escalation, and `rules.bugs.skip_labels`
   — has one changelog entry written with `python3 -m specfuse.loop.changelog_fragments add`, citing
   #3772 and #3447.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
