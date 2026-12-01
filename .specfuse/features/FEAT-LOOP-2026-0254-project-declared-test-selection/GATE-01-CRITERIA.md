### T01#1

- **criterion:** `python3 -m unittest tests.test_declared_test_selection.TestRunsTests -b` fails on HEAD
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTests); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#2

- **criterion:** `TestDefaultsUnchanged` passes: for a unit with no `runs_tests:` and a gate with no
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestDefaultsUnchanged); old-build vs new-build comparison, cmp exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#3

- **criterion:** `TestRunsTests` asserts, from the stub runner's recorded arguments: `produces:` and
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTests)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#4

- **criterion:** Show `TestRunsTests` fails with the union removed (state it in the RESULT's notes).
- **oracle:** mutation in a temp copy: union removed, TestRunsTests FAILED (failures=3)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_narrow_fallback_warning tests.test_narrow_non_py_produces tests.test_changed_file_test_selection -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T02#1

- **criterion:** `tests.test_declared_test_selection.TestRunsTestsDeliverableChecks` fails on HEAD and passes
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTestsDeliverableChecks); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#2

- **criterion:** `TestConfigErrors`'s `runs_tests:` cases pass (remove the skip on those cases only, or split
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestRunsTestsConfigErrors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T02#3

- **criterion:** `python3 -m unittest tests.test_fail_fast_deliverables tests.test_attempt_outcome_contract tests.test_files_changed_auto_repair -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T03#1

- **criterion:** `tests.test_declared_test_selection.TestChangedPathMap` fails on HEAD and passes after
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestChangedPathMap); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#2

- **criterion:** `TestFiringRateReplay` passes: the five rows of #3562's table plus a docs-only change, under
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestFiringRateReplay; config passed as a dict, see FOLLOW-UPS.md)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#3

- **criterion:** `TestConfigErrors`'s map cases pass: a non-mapping `changed_path_map`, a non-list value, a
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestConfigErrors; config passed as a dict)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#4

- **criterion:** Show `TestFiringRateReplay` fails with the "under `test_roots` selects itself" rule removed,
- **oracle:** two mutations in temp copies: TestFiringRateReplay FAILED (failures=1) and (failures=6)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_changed_file_test_selection tests.test_gate_parallel_cache -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0); test_language_aware_narrow_selection, test_changed_file_test_selection, test_gate_parallel_cache
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#1

- **criterion:** `tests.test_declared_test_selection.TestSelectionRecorded` fails on HEAD and passes after
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestSelectionRecorded); pre-feature pinned build control (28 failures, 6 errors)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#2

- **criterion:** `TestShowNarrow` passes: the printed command equals the command the stub runner records when
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestShowNarrow)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_gate_timings tests.test_run_gate_result_wiring tests.test_narrow_fallback_warning tests.test_gate_parallel_cache -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T04H#1

- **criterion:** Both modules fail on HEAD (record the two failing test names in the RESULT's notes) and
- **oracle:** python3 -m unittest tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites -b, inside the 132-test run; red-before rests on the T05 blocked_reason in events.jsonl
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py, tests/test_caller_check_ratchet.py

### T04H#2

- **criterion:** The spawn in `attempt_changed_paths` passes `env=child_env_without_pin_marker()`; nothing
- **oracle:** read of attempt_changed_paths plus test_pin_marker_spawn_sites
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#3

- **criterion:** `resolve_narrow_test_selection` is removed from `specfuse/loop/loop.py`, not added to
- **oracle:** grep -rn resolve_narrow_test_selection specfuse tests --include='*.py' (no output, exit 1)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T04H#4

- **criterion:** `python3 -m unittest tests.test_changed_file_test_selection tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring -b` passes.
- **oracle:** unit-named modules run (132 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_changed_file_test_selection.py

### T05#1

- **criterion:** Before editing, grep the obsolete rule across prose surfaces and record the command and hits
- **oracle:** grep for the obsolete sentence re-run: 6 hits, 5 about other uses of produces:, 1 code docstring
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#2

- **criterion:** `grep -c "runs_tests" ` on each canonical file in `produces:` (the four non-mirror paths) is
- **oracle:** grep -c per canonical file: runs_tests >= 1 on all four; changed_path_map >= 1 on all four
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#3

- **criterion:** `scripts/sync-scaffold.sh` reports the mirrors synced, and
- **oracle:** cmp of the three canonical/mirror pairs (exit 0) plus tests.test_scaffold_data_in_sync; sync-scaffold.sh itself not re-run
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T05#4

- **criterion:** Grep `tests/` for `verification.yml.example`, `methodology.md` and `verification/SKILL.md`;
- **oracle:** 29 modules under tests/ naming the three files: 335 tests, 2 sandbox TLS failures in installed-wheel tests; those 2 re-run unsandboxed, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/loop.py

### T06#1

- **criterion:** `_RepoCase._verify` in `tests/test_declared_test_selection.py` writes the gate under test to
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (38 tests, exit 0); no cfg= in the module; red-before reconstructed on the pre-T06 pinned build with the old mapping shape (MiniYAMLError)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T06#2

- **criterion:** `TestChangedPathMap` and `TestFiringRateReplay` use the entry shape. The replay's map is
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestFiringRateReplay, real verification.yml)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T06#3

- **criterion:** `TestConfigErrors` covers, from a real file: a mapping in place of the list, an entry
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (class TestConfigErrors, real verification.yml)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T06#4

- **criterion:** `specfuse/loop/_miniyaml.py` is unchanged:
- **oracle:** substitute for the git diff (git barred here): cmp of _miniyaml.py against the pre-feature pinned build, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T06#5

- **criterion:** `python3 -m unittest tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring tests.test_changed_file_test_selection tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites -b` passes.
- **oracle:** the six modules the criterion names: 57 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T07#1

- **criterion:** A new test in `tests/test_declared_test_selection.py` (in `TestRunsTestsConfigErrors`, or a
- **oracle:** class TestRunsTestsConfigErrors, exit 0 in the oracle run; on the pre-T07 pinned build FAILED (failures=3)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T07#2

- **criterion:** For the same three files, the `specfuse lint` message names `runs_tests` and says a list
- **oracle:** direct probe of lint_plan.wu_frontmatter_errors and loop.load_wu on six values; TestRunsTestsConfigErrors
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T07#3

- **criterion:** `python3 -m unittest tests.test_declared_test_selection tests.test_lint_covers_load_wu_invariants tests.test_lint_plan_errors tests.test_oracle_set_declared -b` passes.
- **oracle:** the four modules the criterion names: 66 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/lint_plan.py, tests/test_declared_test_selection.py

### T08#1

- **criterion:** The example's `changed_path_map` documentation and its Maven example use the entry shape
- **oracle:** grep -rn changed_path_map docs plugins .specfuse/*.example .specfuse/rules .specfuse/templates; every shape description shows the entry list
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, tests/test_declared_test_selection.py

### T08#2

- **criterion:** A new test, `TestShippedExampleLoads` in `tests/test_declared_test_selection.py`, reads
- **oracle:** TestShippedExampleLoads, exit 0; against the pre-T08 example from the pinned build, MiniYAMLError
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, tests/test_declared_test_selection.py

### T08#3

- **criterion:** `scripts/sync-scaffold.sh` reports the mirrors synced, and
- **oracle:** sync-scaffold.sh on a temp copy: already in sync (43 files checked), exit 0; tests.test_scaffold_data_in_sync plus the oracle module: 42 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, tests/test_declared_test_selection.py

### T09#1

- **criterion:** A new test class, `TestUnparsableMapIsAConfigError` in
- **oracle:** TestUnparsableMapIsAConfigError: green in the feature_oracle run; on the pre-T09 pinned loop.py in a temp copy, FAILED (errors=3), MiniYAMLError line 7
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T09#2

- **criterion:** A file the parser reads keeps today's behaviour: the existing `TestConfigErrors`,
- **oracle:** TestConfigErrors, TestShowNarrow, TestShippedExampleLoads inside the feature_oracle run (41 tests, exit 0); old test text not diffed
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T09#3

- **criterion:** `git diff --exit-code HEAD -- specfuse/loop/_miniyaml.py` exits 0, and
- **oracle:** cmp of _miniyaml.py against the pre-feature pinned build, exit 0 (substitute for git diff, barred here); the four named modules, 105 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T10#1

- **criterion:** The `.specfuse/verification.yml` comment says the selection is the union of the unit's
- **state:** `unverified`
- **covers:** .specfuse/verification.yml, .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example

### T10#2

- **criterion:** The example's `test_roots:` comment says paths under these roots (from `produces:` and
- **oracle:** read of the test_roots comment; sync-scaffold.sh on a temp copy: already in sync (43 files checked), exit 0; cmp of the example mirror, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** .specfuse/verification.yml, .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example

### T10#3

- **criterion:** Each of these exits 1 (no match), recorded in the RESULT's notes:
- **oracle:** both greps as written in the criterion: exit 1
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** .specfuse/verification.yml, .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example

### T10#4

- **criterion:** `python3 -c "from specfuse.loop import loop; g=[x for x in loop.load_verification()['code'] if x['name']=='tests'][0]; print(g['narrow_command'])"`
- **oracle:** loader command printed the narrow_command, exit 0; test_scaffold_data_in_sync (with test_changed_file_test_selection) 9 tests exit 0; test_declared_test_selection 41 tests exit 0, run as two commands
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `2`
- **carried_from_attempt:** `2`
- **covers:** .specfuse/verification.yml, .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example

### T11#1

- **criterion:** Each of these exits 1 (no match), recorded in the RESULT's notes:
- **oracle:** both greps as written in the criterion: exit 1 and exit 1
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py

### T11#2

- **criterion:** `verify()`'s docstring states the union and the fallback (or points at
- **oracle:** read of both docstrings through ast.get_docstring
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py

### T11#3

- **criterion:** Only docstrings change. This prints `same` (record it in the RESULT's notes):
- **oracle:** AST comparison with docstrings removed against the loop.py pinned before T11 (substitute for git show, barred here): same; flipped-constant control: DIFFERENT
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py

### T11#4

- **criterion:** `python3 -m unittest tests.test_declared_test_selection -b` passes.
- **oracle:** python3 -m unittest tests.test_declared_test_selection -v -b (41 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T12#1

- **criterion:** `grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py` exits 1
- **oracle:** grep for the obsolete sentence as the criterion writes it: exit 1
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** tests/test_tiered_verification_e2e.py

### T12#2

- **criterion:** Only the module docstring changes. This prints `same` (record it in the RESULT's notes):
- **oracle:** substitute for the git show command (git barred here): bytecode of the current source against the pre-T12 pytest cache; only the module docstring and one class line number differ; flipped-constant control detected
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** tests/test_tiered_verification_e2e.py

### T12#3

- **criterion:** `python3 -m unittest tests.test_tiered_verification_e2e -b` passes.
- **oracle:** HOME under TMPDIR, python3 -m unittest tests.test_tiered_verification_e2e -b (5 tests, exit 0)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** tests/test_tiered_verification_e2e.py

### T13#1

- **criterion:** A new test in `TestShowNarrow` (`tests/test_declared_test_selection.py`) runs the existing
- **oracle:** test_preview_substitutes_the_feature_dir: FAILED (failures=1) in a temp copy with the pre-T13 pinned loop.py; TestShowNarrow on this tree, 3 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T13#2

- **criterion:** `test_preview_of_a_narrowed_tree` and `test_preview_of_a_fallback_tree` pass unchanged.
- **oracle:** TestShowNarrow -v on this tree: test_preview_of_a_narrowed_tree and test_preview_of_a_fallback_tree ok; helper gained only a defaulted gates= argument (read; old text not diffed)
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T13#3

- **criterion:** `_run_gate`'s behaviour is unchanged: the same string reaches `subprocess`.
- **oracle:** diff of the pre-T13 pinned specfuse/loop against this tree: the two substitution lines moved into _gate_shell_command, which _run_gate calls
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py

### T13#4

- **criterion:** `python3 -m unittest tests.test_declared_test_selection tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites tests.test_run_gate_result_wiring -b` passes.
- **oracle:** HOME under TMPDIR, the four modules the criterion names: 53 tests, exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_declared_test_selection.py
