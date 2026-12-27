---
id: FEAT-LOOP-2026-0268/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/answer_refs.py
  - tests/test_answer_refs.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-27T02:47:19.844961+00:00
duration_seconds: 86.229
cost_usd: 0.391517
input_tokens: 32
output_tokens: 10853
---

# T02 — every human-only field, the missing-reference warning, and the unreachable orchestrator

**Objective.** Extend the check from T01 to all four human-only fields, warn when one has text and
no reference, reject a malformed reference, and skip resolution, with a note, when the orchestrator
cannot be reached.

**Context.**
- The code lives in `specfuse/loop/answer_refs.py` (from T01).
- References: `FEAT-LOOP-2026-0268/T02`; `GATE-01.md` clauses 1–3; PLAN.md decisions 1, 3, 4
  and 6.
- The four pairs:
  - a unit's `re_arm_history[].reason` and `.answer_ref`;
  - a unit's `judge_edit_acknowledged.reason` and `.answer_ref`;
  - a `type: human` unit's `evidence` and `answer_ref`;
  - PLAN.md `judge_disabled_reason` and `judge_disabled_answer_ref`, checked when `judge_disabled`
    is true.
- `type: human` units are the units whose frontmatter `type` is `human`; see
  `tests/test_human_work_unit.py`.
- `judge_disabled` reading: `_judge_disabled` in `loop.py`. Reuse its truthiness; do not import
  `loop.py` at module import time.

**Acceptance criteria.**

1. Red first: the new classes below fail before the change.
2. `FieldsTest`: on an `INIT-` feature, each field with text and no reference prints exactly one
   `WARN:` line naming the file and the field, and the lint still returns no error for it. With a
   matching `needs_human` reference, each field passes. With one changed character, each field is
   an error.
3. `MalformedTest`: a reference that does not match the decision-2 pattern is an error, including
   with `SPECFUSE_ORCH_STATE` unset.
4. `UnreachableTest`: each of these skips resolution with one note line naming the cause, and
   produces no error:
   - `SPECFUSE_ORCH_STATE` unset;
   - no `specfuse` on `PATH`;
   - the fake exiting 1.

   An unknown reference (exit 2) is still an error.
5. `PreviousScaffoldTest`: `lint()` on this repo's own `.specfuse/features/FEAT-LOOP-2026-0267-*`
   folder returns the same errors with and without the rule.
6. `python3 -m unittest tests.test_answer_refs -b` passes.

**Do not touch.** Standing references (T03).

**Verification.** The narrow tier for `implementation`, plus criterion 6.

**Escalation triggers.** None expected.
