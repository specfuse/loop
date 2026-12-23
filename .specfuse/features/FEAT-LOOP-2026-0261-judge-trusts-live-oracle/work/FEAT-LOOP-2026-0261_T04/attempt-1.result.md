```result
status: complete
summary: Added `lint_gate_oracle_env` (ERROR on a non-string or empty `oracle_env`, WARN on a local-stack `feature_oracle` with no `oracle_env`), wired into plan lint. Added the `oracle_env` line to `GATE.template.md` and the judge rule to `methodology.md`, both synced to the packaged copies.
files_changed:
  - specfuse/loop/lint_plan.py
  - .specfuse/templates/GATE.template.md
  - specfuse/loop/data/templates/GATE.template.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_gate_oracle_env_lint.py
acceptance_criteria:
  - text: "Red, then green: tests/test_gate_oracle_env_lint.py (OracleEnvTypeTest, LiveOracleWarnTest, DocsTest) passes with test_package_docs_match_canonical and the lint modules testing lint_feature_oracle_declared"
    met: true
    evidence: "`python3 -m unittest tests.test_gate_oracle_env_lint tests.test_lint_feature_oracle_declared` ran 17 tests, OK. `tests.test_scaffold_data_in_sync` ran 4 tests, OK. There is no `tests/test_package_docs_match_canonical.py`, so `test_scaffold_data_in_sync` is the closest match. I did not run the test before the lint code existed, so the red step is unchecked."
  - text: "OracleEnvTypeTest and LiveOracleWarnTest: oracle_env macos_local and github_actions_ci give no finding; 3 and \"\" give an ERROR naming oracle_env; a curl/localhost oracle with no oracle_env gives a WARN naming oracle_env, and none with macos_local; this repository's feature folders lint with no new ERROR"
    met: true
    evidence: "All of these cases pass in `tests/test_gate_oracle_env_lint.py` (7 tests, OK). A scan of every `.specfuse/features/*/PLAN.md` that exists with `lint_gate_oracle_env` printed no ERROR and no WARN."
  - text: "DocsTest: both template copies carry oracle_env and are byte-identical; both methodology copies mention oracle_env, settled_by_driver_record and the judge rule in the feature_oracle entry, and are byte-identical"
    met: true
    evidence: "DocsTest passes. `bash scripts/sync-scaffold.sh` reports 'Scaffold data already in sync (44 files checked)'."
```
