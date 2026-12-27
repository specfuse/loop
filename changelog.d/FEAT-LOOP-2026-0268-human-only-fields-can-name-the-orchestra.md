---
class: added
trace: FEAT-LOOP-2026-0268
---
Human-only fields can name the orchestrator answer they came from. Each of `re_arm_history[].reason`, `judge_edit_acknowledged.reason` and a `type: human` unit's `evidence` gains an optional sibling `answer_ref` (`judge_edit_acknowledged.answer_ref`, `re_arm_history[].answer_ref`, and `answer_ref` on the unit). PLAN.md gains `judge_disabled_reason`, the reason a feature runs with `judge_disabled: true`, with the optional `judge_disabled_answer_ref`. A reference reads `INIT-YYYY-NNNN#needs_human/<slug>` or `INIT-YYYY-NNNN#standing/<slug>`; a `standing` reference is accepted only in `re_arm_history[].answer_ref`. (#3869)
