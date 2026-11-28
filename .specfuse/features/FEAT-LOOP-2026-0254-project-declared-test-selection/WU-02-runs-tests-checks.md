---
id: FEAT-LOOP-2026-0254/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/lint_plan.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - verify
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-28T23:18:41.120736+00:00
duration_seconds: 313.023
cost_usd: 0.562295
input_tokens: 26
output_tokens: 10474
---

# T02 — `runs_tests:` is checked, and never treated as a deliverable

**Objective.** Turn green the deliverable-check sentence of Definition-of-done clause 2 and the
`runs_tests:` half of clause 6.

**Context.** `FEAT-LOOP-2026-0254/T02`; decision 1 in `PLAN.md`. T01 added the field and the
union.

- `specfuse lint` (`specfuse/loop/lint_plan.py`, the `extra_gates`/`prep`/`oracles` type check)
  rejects a `runs_tests:` that is not a string or a list of strings, naming the file and key.
- At verify time, a `runs_tests:` path under the gate's `test_roots` that does not exist on disk
  is refused as a CONFIGURATION ERROR naming the unit file and the path, before any gate runs,
  in the same shape as an unknown `narrow_selection.format`.
- The deliverable checks (`produces_not_in_diff`, `deliverable_missing`,
  `no_deliverable_files`) read `produces:` only; confirm they never read `runs_tests:`, and pin
  it with a test.

**Acceptance criteria.**

1. `tests.test_declared_test_selection.TestRunsTestsDeliverableChecks` fails on HEAD and passes
   after (remove its skip): an attempt whose only change is a `produces:` file, with an
   unchanged `runs_tests:` path, raises none of the three refusals; the same unit with that path
   moved into `produces:` raises `produces_not_in_diff` (the positive control).
2. `TestConfigErrors`'s `runs_tests:` cases pass (remove the skip on those cases only, or split
   them into their own class): a missing path gives a CONFIGURATION ERROR naming the unit file
   and the path, and the stub runner records no call; `runs_tests: 3` fails `specfuse lint`
   naming `runs_tests`.
3. `python3 -m unittest tests.test_fail_fast_deliverables tests.test_attempt_outcome_contract tests.test_files_changed_auto_repair -b` passes.

**Do not touch.** The union (T01). Map, `always` and their errors (T03). `gate_result` and the
note (T04). Docs (T05).

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If a deliverable check turns out to read anything other than
`produces:`, block and name it rather than special-casing `runs_tests:`.
