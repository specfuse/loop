---
id: FEAT-LOOP-2026-0272/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.50
effort: high
produces:
  - specfuse/loop/close_profile.py
  - specfuse/loop/closing_requirements.py
  - specfuse/loop/lint_closing.py
  - specfuse/loop/loop.py
  - specfuse/loop/arm_eval.py
  - tests/test_close_profile_oracle.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:25:13.131068+00:00
duration_seconds: 163.815
cost_usd: 0.708854
input_tokens: 50
output_tokens: 14916
---

# T01 — walking skeleton: an adopted on-plan close passes without a lesson

**Objective.** Wire the thinnest path end to end so the gate's oracle,
`tests/test_close_profile_oracle.py`, exists and passes: an adopted feature's terminal close that
writes no lesson passes `lint --closing` and `assert_closing_deliverables`, a standalone one still
fails, an off-plan adopted one is held to `full`. Tracer bullet: the explicit key and its lint (T02),
close-intermediate, the skeleton and the prompt (T03), close-p (T04), `plan-next` (T05) and docs
(T06) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0272/T01`; `GATE-01.md` clauses 1 (defaults and off-plan only), 2 and 3
(close only); PLAN.md decisions 4, 6, 11, 16, 17. New module `specfuse/loop/close_profile.py` with
`effective_close_profile(feature_dir, gate_n)` (import `loop.reflection_required` inside the
function). `closing_requirements.Requirement` gains `profiles`; close-b carries `{"full"}`;
`requirements_for(wu_type, profile="full")`. `lint_closing.lint_closing` iterates
`requirements_for(ctx.wu_type, <effective profile>)` (`ClosingContext.off_plan()` already computes
the signal). `loop.assert_closing_deliverables` skips a guard whose registry entry (matched on
`enforced_by == fn.__name__`) excludes the effective profile. Classify `close_profile.py` in
`arm_eval.JUDGE_MODULES`. Fixture patterns: `tests/test_lint_closing.py` (`_init_repo`, `_write_plan`,
`_write_wu`), `tests/test_conditional_reflection.py` (`_write_event` from `tests/test_gate_eval.py`
for a `replan`), `tests/_workspace.integration_workspace` for the guards (they run git in the cwd).

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_oracle.py::LightCloseEndToEndTest::test_adopted_close_without_lesson_passes`
   (new) fails on HEAD.
2. `LightCloseEndToEndTest` builds an adopted feature (`initiative: INIT-2026-0001`) whose `GATE-01.md`
   declares a `feature_oracle`, one done implementation unit with a passing event, and an in-progress
   close carrying `verdict: met`, a `RETROSPECTIVE.md` holding only `## Measurements` (with the
   `### feature_oracle: PASS` line) and the contract `n/a` line, and no `LEARNINGS-pending.md`; it
   asserts `lint_closing.main_closing` returns 0 and `assert_closing_deliverables` returns `(True, "")`.
3. Same class: the same close in a feature without `initiative:` makes both fail naming close-b;
   the adopted feature with a `replan` event on its implementation unit fails the same way, and
   `effective_close_profile` returns `full` with a reason naming the off-plan signal.
4. The test in criterion 1 passes, and so do, by name: `tests.test_closing_requirements`,
   `tests.test_lint_closing`, `tests.test_closing_deliverable_guard`,
   `tests.test_conditional_reflection`, `tests.test_closing_guard_contracts`,
   `tests.test_judge_path_registry`.

**Do not touch.** `lint_plan.py` and the CLI (T02); close-intermediate, the skeleton, the prompt and
`adopt_feature.py` (T03, T06); the contract section's check (T04); `gate_eval.py`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4;
`python3 -c "from specfuse.loop.close_profile import effective_close_profile"`.

**Escalation triggers.** If an existing test pins `requirements_for`'s signature or the guard list
and fails, the `full` path changed: fix the change, never the test. If `effective_close_profile` is
absent from the files you edited, emit `status: blocked`.
