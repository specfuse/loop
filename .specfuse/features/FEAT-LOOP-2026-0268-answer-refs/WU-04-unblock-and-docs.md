---
id: FEAT-LOOP-2026-0268/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
effort: medium
produces:
  - plugins/specfuse/skills/unblock-wu/SKILL.md
  - .specfuse/skills/unblock-wu/SKILL.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_answer_refs_docs.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-27T02:50:41.791079+00:00
duration_seconds: 39.72
cost_usd: 0.194417
input_tokens: 10
output_tokens: 3211
---

# T04 — `unblock-wu` records the evidence and the reference; the contract is documented

**Objective.** When a unit is re-armed after `could_not_run`, the re-arming session copies the
failure's evidence into the re-arm entry and records the orchestrator reference the reply came
from. Document the fields and the rule.

**Context.**
- References: `FEAT-LOOP-2026-0268/T04`; `GATE-01.md` clause 5; PLAN.md decisions 1, 2, 5 and 6.
- The canonical skill is `plugins/specfuse/skills/unblock-wu/SKILL.md`. It syncs to
  `.specfuse/skills/unblock-wu/SKILL.md`, and the two must stay identical (the skill sync test
  checks this).
- The re-arm entry shape is in that skill's "Append to `re_arm_history`" step. Add `answer_ref`
  (optional) and `failure_evidence` (when the unit's last `attempt_outcome` is `could_not_run`:
  `gate`, `command`, `output` copied from that event as single-line double-quoted strings).
- The skill never authors the operator's reason, and this change must not weaken that rule.
- Docs: `docs/methodology.md`, near the `could_not_run` outcome row and the `judge_disabled`
  paragraph. The packaged copy `specfuse/loop/data/docs/methodology.md` must stay identical.

**Acceptance criteria.**

1. Red first: `tests/test_answer_refs_docs.py` (new) fails on HEAD.
2. Both skill copies are identical. They name `failure_evidence` with `gate`, `command` and
   `output`, copied from the last `could_not_run` event, and an optional `answer_ref`. The rule
   that the reason is the operator's own words is unchanged.
3. `docs/methodology.md` and its packaged copy name:
   - the four human-only fields and `answer_ref`;
   - `judge_disabled_reason` and `judge_disabled_answer_ref`;
   - `failure_evidence`;
   - the reference pattern;
   - the standing-reference conditions;
   - `SPECFUSE_ORCH_STATE`;
   - that the rule applies to `INIT-` features only.

   The docs test asserts each of these.
4. `python3 -m unittest tests.test_answer_refs_docs tests.test_answer_refs -b` passes, and so do the
   skill-sync and scaffold-data-sync tests.

**Do not touch.** Code in `specfuse/loop/`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** None expected.
