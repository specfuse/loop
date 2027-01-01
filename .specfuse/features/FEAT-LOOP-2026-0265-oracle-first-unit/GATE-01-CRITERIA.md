### T01#1

- **criterion:** Red first: `tests/test_oracle_reach_oracle.py::OracleReachEndToEndTest::test_oracle_naming_a_later_units_module_warns`
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_oracle_reach.py, tests/test_oracle_reach_oracle.py

### T01#2

- **criterion:** `OracleReachEndToEndTest` (clause 1): the 0262 shape prints exactly one oracle-reach line naming
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_oracle_reach.py, tests/test_oracle_reach_oracle.py

### T01#3

- **criterion:** `python3 -m specfuse.loop.lint_plan .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit`
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_oracle_reach.py, tests/test_oracle_reach_oracle.py

### T01#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_oracle_reach.py, tests/test_oracle_reach_oracle.py

### T02#1

- **criterion:** Red first: `tests/test_oracle_reach_order.py::DispatchOrderTest::test_file_the_second_root_produces_is_red_after_the_first_root`
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_order.py, tests/test_oracle_reach_oracle.py

### T02#2

- **criterion:** `DispatchOrderTest` (clause 2): two roots A, B (plan order A, B) — a file B produces is red after
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_order.py, tests/test_oracle_reach_oracle.py

### T02#3

- **criterion:** `tests/test_oracle_reach_oracle.py` gains `TwoFirstUnitsEndToEndTest`: through the CLI, the
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_order.py, tests/test_oracle_reach_oracle.py

### T02#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_order.py, tests/test_oracle_reach_oracle.py

### T03#1

- **criterion:** Red first: `tests/test_oracle_reach_source_scan.py::SourceScanTest::test_module_level_import_of_a_later_units_module_warns`
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_source_scan.py, tests/test_oracle_reach_oracle.py

### T03#2

- **criterion:** `SourceScanTest` (clause 3): absolute and relative module-level imports of an absent produced
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_source_scan.py, tests/test_oracle_reach_oracle.py

### T03#3

- **criterion:** `tests/test_oracle_reach_oracle.py` gains `ConsumerShapeEndToEndTest`: through the CLI, an
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_source_scan.py, tests/test_oracle_reach_oracle.py

### T03#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/oracle_reach.py, tests/test_oracle_reach_source_scan.py, tests/test_oracle_reach_oracle.py

### T04#1

- **criterion:** Red first: `tests/test_oracle_reach_arming.py::ArmingFlagTest::test_arming_flag_turns_a_definite_finding_into_an_error_and_exit_1`
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_oracle_reach_arming.py, tests/test_oracle_reach_oracle.py

### T04#2

- **criterion:** `ArmingFlagTest`: through the CLI on the 0262 fixture, `--arming` prints an `ERROR:` line and
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_oracle_reach_arming.py, tests/test_oracle_reach_oracle.py

### T04#3

- **criterion:** `tests/test_oracle_reach_oracle.py` gains `ArmingEndToEndTest` (the `--arming` exit-code pair
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_oracle_reach_arming.py, tests/test_oracle_reach_oracle.py

### T04#4

- **criterion:** Probe (`planning-discipline.md` §4): run `python3 -m specfuse.loop.lint_plan <folder>` for every
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_oracle_reach_arming.py, tests/test_oracle_reach_oracle.py

### T04#5

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_oracle_reach_arming.py, tests/test_oracle_reach_oracle.py

### T05#1

- **criterion:** Red first: `tests/test_oracle_reach_docs.py::OracleReachDocsTest::test_each_surface_names_the_check_and_the_fix`
- **state:** `unverified`
- **covers:** .specfuse/rules/planning-discipline.md, specfuse/loop/data/rules/planning-discipline.md, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, .specfuse/skills/authoring-work-units/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_oracle_reach_docs.py

### T05#2

- **criterion:** `OracleReachDocsTest`: `planning-discipline.md` has a `## 6.` heading naming the oracle and
- **state:** `unverified`
- **covers:** .specfuse/rules/planning-discipline.md, specfuse/loop/data/rules/planning-discipline.md, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, .specfuse/skills/authoring-work-units/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_oracle_reach_docs.py

### T05#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** .specfuse/rules/planning-discipline.md, specfuse/loop/data/rules/planning-discipline.md, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, .specfuse/skills/authoring-work-units/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_oracle_reach_docs.py
