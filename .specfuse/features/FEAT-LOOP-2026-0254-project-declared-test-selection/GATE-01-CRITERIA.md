### T01#1

- **criterion:** `python3 -m unittest tests.test_declared_test_selection.TestRunsTests -b` fails on HEAD
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#2

- **criterion:** `TestDefaultsUnchanged` passes: for a unit with no `runs_tests:` and a gate with no
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#3

- **criterion:** `TestRunsTests` asserts, from the stub runner's recorded arguments: `produces:` and
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#4

- **criterion:** Show `TestRunsTests` fails with the union removed (state it in the RESULT's notes).
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_narrow_fallback_warning tests.test_narrow_non_py_produces tests.test_changed_file_test_selection -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T02#1

- **criterion:** `tests.test_declared_test_selection.TestRunsTestsDeliverableChecks` fails on HEAD and passes
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#2

- **criterion:** `TestConfigErrors`'s `runs_tests:` cases pass (remove the skip on those cases only, or split
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#3

- **criterion:** `python3 -m unittest tests.test_fail_fast_deliverables tests.test_attempt_outcome_contract tests.test_files_changed_auto_repair -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T03#1

- **criterion:** `tests.test_declared_test_selection.TestChangedPathMap` fails on HEAD and passes after
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#2

- **criterion:** `TestFiringRateReplay` passes: the five rows of #3562's table plus a docs-only change, under
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#3

- **criterion:** `TestConfigErrors`'s map cases pass: a non-mapping `changed_path_map`, a non-list value, a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#4

- **criterion:** Show `TestFiringRateReplay` fails with the "under `test_roots` selects itself" rule removed,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_changed_file_test_selection tests.test_gate_parallel_cache -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#1

- **criterion:** `tests.test_declared_test_selection.TestSelectionRecorded` fails on HEAD and passes after
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#2

- **criterion:** `TestShowNarrow` passes: the printed command equals the command the stub runner records when
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_gate_timings tests.test_run_gate_result_wiring tests.test_narrow_fallback_warning tests.test_gate_parallel_cache -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04H#1

- **criterion:** Both modules fail on HEAD (record the two failing test names in the RESULT's notes) and
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#2

- **criterion:** The spawn in `attempt_changed_paths` passes `env=child_env_without_pin_marker()`; nothing
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#3

- **criterion:** `resolve_narrow_test_selection` is removed from `specfuse/loop/loop.py`, not added to
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#4

- **criterion:** `python3 -m unittest tests.test_changed_file_test_selection tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T05#1

- **criterion:** Before editing, grep the obsolete rule across prose surfaces and record the command and hits
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#2

- **criterion:** `grep -c "runs_tests" ` on each canonical file in `produces:` (the four non-mirror paths) is
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#3

- **criterion:** `scripts/sync-scaffold.sh` reports the mirrors synced, and
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#4

- **criterion:** Grep `tests/` for `verification.yml.example`, `methodology.md` and `verification/SKILL.md`;
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py
