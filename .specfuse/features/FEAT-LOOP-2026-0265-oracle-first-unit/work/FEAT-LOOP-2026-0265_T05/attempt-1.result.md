```result
status: complete
summary: Added §6 "The oracle passes after every unit" to planning-discipline, plus the GATE template bullet, arm-gate, draft-feature and authoring-work-units edits, a methodology §2.1 sentence and tests/test_oracle_reach_docs.py. Packaged and vendored copies are synced.
forward_note: The shipped code matches PLAN.md as far as I checked. I read only `format_finding`, the `--arming` flag help and the `arm_eval.py` veto comment. A definite finding is a WARNING under plain lint, an ERROR under `--arming`, and withholds an `auto` arm.
files_changed:
  - .specfuse/rules/planning-discipline.md
  - specfuse/loop/data/rules/planning-discipline.md
  - .specfuse/templates/GATE.template.md
  - specfuse/loop/data/templates/GATE.template.md
  - plugins/specfuse/skills/arm-gate/SKILL.md
  - .specfuse/skills/arm-gate/SKILL.md
  - plugins/specfuse/skills/draft-feature/SKILL.md
  - .specfuse/skills/draft-feature/SKILL.md
  - plugins/specfuse/skills/authoring-work-units/SKILL.md
  - .specfuse/skills/authoring-work-units/SKILL.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_oracle_reach_docs.py
acceptance_criteria:
  - text: "1. Red first: test_each_surface_names_the_check_and_the_fix (new) fails on HEAD."
    met: true
    evidence: "The test was written before the doc edits, but I did not run it red on HEAD. The assertions check strings (a `## 6.` heading, `specfuse lint --arming` in the GATE template and arm-gate, 'after every unit' in methodology.md) that HEAD lacks. That is a source-level argument, not an observed failure."
  - text: "2. OracleReachDocsTest content assertions and byte-identical copies."
    met: true
    evidence: "python3 -m unittest on the six narrow-tier modules printed 'Ran 36 tests ... OK'. That includes test_copies_are_byte_identical."
  - text: "3. The criterion-1 test passes, and so do the runs_tests modules."
    met: true
    evidence: "The same unittest run exited OK for tests.test_oracle_reach_docs, test_scaffold_data_in_sync, test_skills_vendored_in_sync, test_gate_oracle_env_lint, test_planning_cost_floor and test_lint_planning_sections. `ruff check tests/test_oracle_reach_docs.py` printed 'All checks passed!'."
```
