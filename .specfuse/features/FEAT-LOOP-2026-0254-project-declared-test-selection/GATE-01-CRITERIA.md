### T01#1

- **criterion:** `python3 -m unittest tests.test_declared_test_selection.TestRunsTests -b` fails on HEAD
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTests); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#2

- **criterion:** `TestDefaultsUnchanged` passes: for a unit with no `runs_tests:` and a gate with no
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestDefaultsUnchanged); old-build vs new-build comparison, cmp exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#3

- **criterion:** `TestRunsTests` asserts, from the stub runner's recorded arguments: `produces:` and
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTests)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#4

- **criterion:** Show `TestRunsTests` fails with the union removed (state it in the RESULT's notes).
- **oracle:** mutation in a temp copy: union removed, TestRunsTests FAILED (failures=3)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_narrow_fallback_warning tests.test_narrow_non_py_produces tests.test_changed_file_test_selection -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T02#1

- **criterion:** `tests.test_declared_test_selection.TestRunsTestsDeliverableChecks` fails on HEAD and passes
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTestsDeliverableChecks); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#2

- **criterion:** `TestConfigErrors`'s `runs_tests:` cases pass (remove the skip on those cases only, or split
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTestsConfigErrors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#3

- **criterion:** `python3 -m unittest tests.test_fail_fast_deliverables tests.test_attempt_outcome_contract tests.test_files_changed_auto_repair -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T03#1

- **criterion:** `tests.test_declared_test_selection.TestChangedPathMap` fails on HEAD and passes after
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestChangedPathMap); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#2

- **criterion:** `TestFiringRateReplay` passes: the five rows of #3562's table plus a docs-only change, under
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestFiringRateReplay; config passed as a dict, see FOLLOW-UPS.md)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#3

- **criterion:** `TestConfigErrors`'s map cases pass: a non-mapping `changed_path_map`, a non-list value, a
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestConfigErrors; config passed as a dict)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#4

- **criterion:** Show `TestFiringRateReplay` fails with the "under `test_roots` selects itself" rule removed,
- **oracle:** two mutations in temp copies: TestFiringRateReplay FAILED (failures=1) and (failures=6)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_changed_file_test_selection tests.test_gate_parallel_cache -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0); test_language_aware_narrow_selection, test_changed_file_test_selection, test_gate_parallel_cache
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#1

- **criterion:** `tests.test_declared_test_selection.TestSelectionRecorded` fails on HEAD and passes after
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestSelectionRecorded); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#2

- **criterion:** `TestShowNarrow` passes: the printed command equals the command the stub runner records when
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestShowNarrow)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_gate_timings tests.test_run_gate_result_wiring tests.test_narrow_fallback_warning tests.test_gate_parallel_cache -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04H#1

- **criterion:** Both modules fail on HEAD (record the two failing test names in the RESULT's notes) and
- **oracle:** python3 -m unittest tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites -b, inside the 132-test run; red-before rests on the T05 blocked_reason in events.jsonl
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#2

- **criterion:** The spawn in `attempt_changed_paths` passes `env=child_env_without_pin_marker()`; nothing
- **oracle:** read of attempt_changed_paths plus test_pin_marker_spawn_sites
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#3

- **criterion:** `resolve_narrow_test_selection` is removed from `specfuse/loop/loop.py`, not added to
- **oracle:** grep -rn resolve_narrow_test_selection specfuse tests --include='*.py' (no output, exit 1)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#4

- **criterion:** `python3 -m unittest tests.test_changed_file_test_selection tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T05#1

- **criterion:** Before editing, grep the obsolete rule across prose surfaces and record the command and hits
- **oracle:** grep for the obsolete sentence re-run: 6 hits, 5 about other uses of produces:, 1 code docstring
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#2

- **criterion:** `grep -c "runs_tests" ` on each canonical file in `produces:` (the four non-mirror paths) is
- **oracle:** grep -c per canonical file: runs_tests >= 1 on all four; changed_path_map >= 1 on all four
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#3

- **criterion:** `scripts/sync-scaffold.sh` reports the mirrors synced, and
- **oracle:** cmp of the three canonical/mirror pairs (exit 0) plus tests.test_scaffold_data_in_sync; sync-scaffold.sh itself not re-run
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#4

- **criterion:** Grep `tests/` for `verification.yml.example`, `methodology.md` and `verification/SKILL.md`;
- **oracle:** the grep-matched test modules: 297 tests, 295 pass sandboxed; the 2 wheel-build tests pass re-run with network
- **kind:** `broad`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py
