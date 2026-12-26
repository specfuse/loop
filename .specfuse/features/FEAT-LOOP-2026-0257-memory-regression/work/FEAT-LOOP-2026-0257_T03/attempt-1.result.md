```result
status: complete
summary: monitor-lint now validates `memory-regression` keys, naming the offending key. The schema doc, its packaged copy and the example declare the check.
forward_note: tests/test_monitoring_example.py requires the example to declare every check type live, so the `memory-regression` check in the example is uncommented. It carries explanatory comments.
files_changed:
  - specfuse/loop/lint_monitoring.py
  - tests/test_lint_monitoring_memory_regression.py
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
acceptance_criteria:
  - text: Red first — tests/test_lint_monitoring_memory_regression.py (new) fails on HEAD
    met: true
    evidence: First run before the lint change, "FAILED (failures=26)". It passes after.
  - text: Each GATE-01 clause 5 lint rule has a rejecting case whose finding names the key, and a valid check with every optional key set lints clean
    met: true
    evidence: Tests test_missing_deploy_signal, test_unknown_deploy_signal_kind, test_missing_window_after_deploy, test_invalid_window_after_deploy, test_invalid_at_age, test_at_age_longer_than_window, test_bad_ratio, test_bad_min_delta, test_bad_container, test_targets_rejected and test_every_optional_key_valid.
  - text: Existing valid fixtures still lint clean
    met: true
    evidence: test_existing_checks_still_lint_clean, test_repo_example_lints_clean, and tests.test_monitoring_example passes.
  - text: Schema doc and packaged copy identical after sync, and document the check as in Context. The example declares one memory-regression check.
    met: true
    evidence: scripts/sync-scaffold.sh synced both files, and tests.test_scaffold_data_in_sync passes. The doc has a new check-type row and a `targets` forbidden row. The example has one check.
  - text: The named unittest modules and every docs/example parity module pass
    met: true
    evidence: tests.test_lint_monitoring_memory_regression, tests.test_lint_monitoring and tests.test_memory_regression pass. A run of all 19 modules matching monitoring-schema, monitoring.yml.example or CHECK_TYPES plus test_lint_monitoring ran 350 tests, OK (1 skipped). ruff passes on the two edited .py files.
```
