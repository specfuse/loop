### T01#1

- **criterion:** Red first: `tests/test_close_suite_oracle.py::CloseSuiteEndToEndTest::test_first_terminal_close_runs_close_suite_once`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, tests/test_close_suite_oracle.py

### T01#2

- **criterion:** `CloseSuiteEndToEndTest`: `loop.run` on a fixture whose `code` set has `tests` and a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, tests/test_close_suite_oracle.py

### T01#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, tests/test_close_suite_oracle.py

### T02#1

- **criterion:** Red first: `tests/test_reuse_tree_key.py::ReuseTreeKeyTest::test_changelog_only_change_keeps_the_key`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/changelog_fragments.py, tests/test_reuse_tree_key.py, tests/test_close_suite_oracle.py

### T02#2

- **criterion:** `ReuseTreeKeyTest`: in `single` mode a commit touching only `CHANGELOG.md`, and in `fragments`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/changelog_fragments.py, tests/test_reuse_tree_key.py, tests/test_close_suite_oracle.py

### T02#3

- **criterion:** `tests/test_close_suite_oracle.py` gains `ChangelogOnlyReCloseTest`: after a first close, a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/changelog_fragments.py, tests/test_reuse_tree_key.py, tests/test_close_suite_oracle.py

### T02#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/changelog_fragments.py, tests/test_reuse_tree_key.py, tests/test_close_suite_oracle.py

### T03#1

- **criterion:** Red first: `tests/test_close_suite_events.py::ReuseEventTest::test_close_suite_reuse_names_the_result_it_reuses`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_close_suite_events.py, tests/test_close_suite_oracle.py

### T03#2

- **criterion:** `ReuseEventTest`: a second `pre_close_verification` at the same key emits one
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_close_suite_events.py, tests/test_close_suite_oracle.py

### T03#3

- **criterion:** `tests/test_close_suite_oracle.py::ReCloseTest` asserts the `close_suite_reused` event on its
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_close_suite_events.py, tests/test_close_suite_oracle.py

### T03#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_close_suite_events.py, tests/test_close_suite_oracle.py

### T04#1

- **criterion:** Red first: `tests/test_close_suite_told.py::ClosePromptSectionTest::test_terminal_close_prompt_names_both_records`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/judge.py, tests/test_close_suite_told.py

### T04#2

- **criterion:** `ClosePromptSectionTest`: after `prepare_unit_dispatch` (prep and oracles stubbed), a terminal
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/judge.py, tests/test_close_suite_told.py

### T04#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/judge.py, tests/test_close_suite_told.py

### T05#1

- **criterion:** Red first: `tests/test_gate_tier_values.py::GateTierValuesTest::test_unknown_tier_is_a_configuration_error`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_gate_tier_values.py

### T05#2

- **criterion:** `GateTierValuesTest`: `order_gate_set` raises naming the gate and `narrow, broad, close` for
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_gate_tier_values.py

### T05#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules, `tests/test_close_suite_oracle.py`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_gate_tier_values.py

### T06#1

- **criterion:** Red first: `tests/test_close_suite_docs.py::CloseSuiteDocsTest::test_every_tier_broad_surface_names_tier_close`
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, .specfuse/rules/verification-discipline.md, specfuse/loop/data/rules/verification-discipline.md, .specfuse/rules/result-contract.md, specfuse/loop/data/rules/result-contract.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/derive-verification/SKILL.md, .specfuse/skills/derive-verification/SKILL.md, tests/test_close_suite_docs.py

### T06#2

- **criterion:** `CloseSuiteDocsTest`: each canonical file in `produces:` other than the test names
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, .specfuse/rules/verification-discipline.md, specfuse/loop/data/rules/verification-discipline.md, .specfuse/rules/result-contract.md, specfuse/loop/data/rules/result-contract.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/derive-verification/SKILL.md, .specfuse/skills/derive-verification/SKILL.md, tests/test_close_suite_docs.py

### T06#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, .specfuse/rules/verification-discipline.md, specfuse/loop/data/rules/verification-discipline.md, .specfuse/rules/result-contract.md, specfuse/loop/data/rules/result-contract.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, .specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/derive-verification/SKILL.md, .specfuse/skills/derive-verification/SKILL.md, tests/test_close_suite_docs.py
