### T01#1

- **criterion:** Red first: `tests/test_close_profile_oracle.py::LightCloseEndToEndTest::test_adopted_close_without_lesson_passes`
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, specfuse/loop/arm_eval.py, tests/test_close_profile_oracle.py

### T01#2

- **criterion:** `LightCloseEndToEndTest` builds an adopted feature (`initiative: INIT-2026-0001`) whose `GATE-01.md`
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, specfuse/loop/arm_eval.py, tests/test_close_profile_oracle.py

### T01#3

- **criterion:** Same class: the same close in a feature without `initiative:` makes both fail naming close-b;
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, specfuse/loop/arm_eval.py, tests/test_close_profile_oracle.py

### T01#4

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_closing_requirements`,
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, specfuse/loop/arm_eval.py, tests/test_close_profile_oracle.py

### T02#1

- **criterion:** Red first: `tests/test_close_profile_resolution.py::DeclaredProfileTest::test_explicit_full_overrides_initiative`
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/lint_plan.py, tests/test_close_profile_resolution.py

### T02#2

- **criterion:** `DeclaredProfileTest`: no key + `initiative:` → `light`/`initiative`; no key, or an empty
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/lint_plan.py, tests/test_close_profile_resolution.py

### T02#3

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
- **state:** `unverified`
- **covers:** specfuse/loop/close_profile.py, specfuse/loop/lint_plan.py, tests/test_close_profile_resolution.py

### T03#1

- **criterion:** Red first: `tests/test_close_profile_readers.py::LightSkeletonTest::test_light_close_skeleton_has_measurements_and_contract_headings`
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/loop.py, tests/test_close_profile_readers.py

### T03#2

- **criterion:** `LightSkeletonTest`: an adopted on-plan close gets both headings once across two calls, and no
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/loop.py, tests/test_close_profile_readers.py

### T03#3

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/loop.py, tests/test_close_profile_readers.py

### T04#1

- **criterion:** Red first: `tests/test_close_profile_contract_check.py::ContractTaggingTest::test_planned_quote_absent_from_plan_fails`
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, tests/test_close_profile_contract_check.py

### T04#2

- **criterion:** `ContractTaggingTest`, under `light`: a bullet tagged `planned:` with a quote found in `PLAN.md`
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, tests/test_close_profile_contract_check.py

### T04#3

- **criterion:** `UnplannedHaltTest`: an `unplanned` bullet on a light terminal close whose guards pass leaves the
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, tests/test_close_profile_contract_check.py

### T04#4

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
- **state:** `unverified`
- **covers:** specfuse/loop/closing_requirements.py, specfuse/loop/lint_closing.py, specfuse/loop/loop.py, tests/test_close_profile_contract_check.py

### T05#1

- **criterion:** Red first: `tests/test_close_profile_plan_next.py::AdoptedPlanNextTest::test_on_plan_drafted_next_gate_auto_closes`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_close_profile_plan_next.py

### T05#2

- **criterion:** `AdoptedPlanNextTest`: the on-plan adopted case writes the review stub, marks the unit `done`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_close_profile_plan_next.py

### T05#3

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_close_profile_plan_next.py

### T06#1

- **criterion:** Red first: `tests/test_close_profile_docs.py::CloseProfileDocsTest::test_rule_names_both_profiles_and_the_fallback`
- **state:** `unverified`
- **covers:** .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, specfuse/loop/adopt_feature.py, tests/test_close_profile_docs.py

### T06#2

- **criterion:** `CloseProfileDocsTest` asserts: the rule names `close_profile`, `full`, `light`, `initiative:`,
- **state:** `unverified`
- **covers:** .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, specfuse/loop/adopt_feature.py, tests/test_close_profile_docs.py

### T06#3

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_scaffold_data_in_sync`,
- **state:** `unverified`
- **covers:** .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, plugins/specfuse/skills/arm-gate/SKILL.md, .specfuse/skills/arm-gate/SKILL.md, specfuse/loop/adopt_feature.py, tests/test_close_profile_docs.py
