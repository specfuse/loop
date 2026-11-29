---
id: FEAT-LOOP-2026-0254/T07
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.75
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/lint_plan.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - load_wu
model: sonnet
effort: medium
gate_set: code
duration_seconds: 144.799
cost_usd: 0.240273
input_tokens: 16
output_tokens: 4518
re_arm_count: 1
re_arm_history:
  -
    timestamp: 2026-11-29T02:52:44+00:00
    prior_status: blocked_human
    prior_attempts: 0
    prior_cost_usd: 0.307483
    prior_duration_seconds: 207.349
    reason: "Drafter's spec defect, corrected: AC3 named a test module that does not exist, and the mapping case is the block-style list, not the flow spelling. Re-armed under the operator's go to run T06-T08."
cumulative_cost_usd: 0.307483
cumulative_duration_seconds: 207.349
cumulative_input_tokens: 22
cumulative_output_tokens: 8046
cumulative_attempts: 0
folded_through_re_arm: 1
driver_version: 0.34.0
started_at: 2026-11-29T02:52:52.474081+00:00
---

# T07 — a `runs_tests:` item that is not a string fails the unit's parse

**Objective.** Discharge #3653: turn Definition-of-done clause 6's `runs_tests:` half green.

**Context.** `FEAT-LOOP-2026-0254/T07`; `FOLLOW-UPS.md` "Definition of done 6". `load_wu` in
`specfuse/loop/loop.py` applies `str()` to each `runs_tests:` item, so `[3]`, `[true]` and a
block-style list holding a mapping (`runs_tests:` then `  - a: b`) parse as `['3']`, `['True']`
and `["{'a': 'b'}"]`. The flow spelling `[{a: b}]` is already a `MiniYAMLError` in the
frontmatter reader and needs no new check. `specfuse lint` rejects all
three, but its message ends `got 'list'`. This unit edits `loop.py` and `lint_plan.py`; it
does not create them.

**Acceptance criteria.**

1. A new test in `tests/test_declared_test_selection.py` (in `TestRunsTestsConfigErrors`, or a
   class next to it) writes unit files whose `runs_tests:` is `[3]`, `[true]` and the block-style list holding a mapping
   (`runs_tests:` followed by `  - a: b`).
   It fails on HEAD (record its name in the RESULT's notes) and passes after: `loop.load_wu`
   raises for each, naming `runs_tests` and the offending item.
2. For the same three files, the `specfuse lint` message names `runs_tests` and says a list
   item is not a string (it no longer ends `got 'list'`). A list of strings and a single
   string still parse and lint clean.
3. `python3 -m unittest tests.test_declared_test_selection tests.test_lint_covers_load_wu_invariants tests.test_lint_plan_errors tests.test_oracle_set_declared -b` passes.

**Do not touch.** `changed_path_map` code (T06). The other keys sharing the `lint_plan.py`
type check (`extra_gates`, `prep`, `oracles`): their messages stay as they are.

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If tightening `load_wu` makes an existing feature folder in
`.specfuse/features/` fail to parse, block and name the folder.
