---
id: FEAT-LOOP-2026-0254/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - resolve_narrow_test_selection
  - load_wu
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-28T23:17:16.773715+00:00
duration_seconds: 83.49
cost_usd: 0.513319
input_tokens: 20
output_tokens: 9515
---

# T01 — walking skeleton: a unit's `runs_tests:` joins the per-attempt selection

**Objective.** Make the gate's `feature_oracle` runnable and turn Definition-of-done clause 1
and clause 2 (apart from its deliverable-check sentence) green. This is the tracer bullet: stubs
are allowed here only.

**Context.** `FEAT-LOOP-2026-0254/T01`; decisions 1 and 7 in `PLAN.md`; the absent-key table in
`GATE-01.md`.

- Create `tests/test_declared_test_selection.py` with one class per clause 1–7:
  `TestDefaultsUnchanged`, `TestRunsTests`, `TestRunsTestsDeliverableChecks`,
  `TestChangedPathMap`, `TestFiringRateReplay`, `TestSelectionRecorded`,
  `TestConfigErrors`, `TestShowNarrow`. Every class except the first two carries
  `@unittest.skip("owned by FEAT-LOOP-2026-0254/Tnn")` naming its owner (T02: deliverable
  checks and the `runs_tests:` half of config errors; T03: map, replay, the map half of config
  errors; T04: recorded, preview).
- The tests build a temporary repository and a `verification.yml` whose `tests` gate declares a
  `narrow_command` running a stub runner script that writes its arguments to a file, and call
  `verify()` (not the resolver directly) so the path exercised is the one an attempt takes.
- In `specfuse/loop/loop.py`, add `runs_tests: list[str]` to `WorkUnit` (default empty), parsed in `load_wu` like `prep`/`oracles` (a
  string or a list of strings). In `resolve_narrow_test_selection`, union the `runs_tests:`
  paths with the `produces:` paths before rendering: the same `test_roots` filter, the same
  `render_selected_tests`, each item once, sorted.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_declared_test_selection.TestRunsTests -b` fails on HEAD
   (the module does not exist) and passes after.
2. `TestDefaultsUnchanged` passes: for a unit with no `runs_tests:` and a gate with no
   `changed_path_map`/`always`, the resolved command and `narrow_fallback_note` text equal the
   strings HEAD produces for the default, Maven (`format: class_name`, `separator: ","`) and
   Gradle (`item_template: "--tests {module}"`) shapes, and an empty selection still runs the
   gate's full `command`. Assert the strings, not a flag.
3. `TestRunsTests` asserts, from the stub runner's recorded arguments: `produces:` and
   `runs_tests:` paths both selected; a path in both appears once; a `runs_tests:` path outside
   `test_roots` is not selected; with only `runs_tests:` set, the gate narrows.
4. Show `TestRunsTests` fails with the union removed (state it in the RESULT's notes).
5. `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_narrow_fallback_warning tests.test_narrow_non_py_produces tests.test_changed_file_test_selection -b` passes.

**Do not touch.** Deliverable checks and lint (T02). Changed paths, map and `always` (T03).
`gate_result` payload, the fallback note's wording and `--show-narrow` (T04). Docs (T05). The
coverage-derived half (`select_tests_for_changed_files`, `CHANGED_FILE_SELECTION_ENABLED`).

**Verification.** The narrow tier for `implementation`, plus AC5's command.

**Escalation triggers.** If clause 1's byte-identity cannot hold with `runs_tests:` absent,
block and name the differing string rather than updating the expected value.
