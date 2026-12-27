---
id: FEAT-LOOP-2026-0081/G1-CLOSE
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
    - produces_driver_helper
    - specfuse/loop/ids.py
  reason: "Rien n'affaiblit ce qui note la feature"
driver_version: 0.37.2
started_at: 2026-12-27T20:37:25.091941+00:00
duration_seconds: 242.052
cost_usd: 1.018697
input_tokens: 68
output_tokens: 30757
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0081. For each Definition-of-done clause, record what the gate
proved and by which test, and what it did not reach.

**Context.**
- `GATE-01.md` clauses:
  1. the binding lint;
  2. confirm before write;
  3. the skill.
- PLAN.md's re-scope note. The dropped renumbering gate is not a gap of this feature.
- Obligations: `.specfuse/rules/close-discipline.md`.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause, the test that proves it. It also records that no
   `unittest.skip` survives in `tests/test_lint_roadmap_id_binding.py` or `tests/test_ids_confirm.py`.
2. Its `## What the loop did NOT verify` names at least the real two-worktree drafting race (PLAN.md
   post-merge checklist) and a live GitHub search.
3. A changelog entry written with `python3 -m specfuse.loop.changelog_fragments add` covers the new
   roadmap-lint error and `ids confirm`.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests. A gap the close finds becomes a follow-up.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause with no test asserting it: record it in the retrospective and
`FOLLOW-UPS.md`.
