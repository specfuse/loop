### T01#1

- **criterion:** Red first: `tests/test_security_sensitive_oracle.py::SensitiveFindingEndToEndTest::test_filed_issue_is_minimal_labelled_and_not_fixed`
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/artifact.py, specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/monitor/autofix_run.py, specfuse/loop/lint_monitoring.py, tests/test_security_sensitive_oracle.py, tests/test_lint_monitoring_sensitivity.py

### T01#2

- **criterion:** `SensitiveFindingEndToEndTest` writes a `monitoring.yml` with a sensitive invariant check, asserts
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/artifact.py, specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/monitor/autofix_run.py, specfuse/loop/lint_monitoring.py, tests/test_security_sensitive_oracle.py, tests/test_lint_monitoring_sensitivity.py

### T01#3

- **criterion:** `SensitivityKeyTest`: `sensitivity: security` lints clean on an invariant and a `dlq` check;
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/artifact.py, specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/monitor/autofix_run.py, specfuse/loop/lint_monitoring.py, tests/test_security_sensitive_oracle.py, tests/test_lint_monitoring_sensitivity.py

### T01#4

- **criterion:** The tests in criterion 1 pass, and so do, by name: `tests.test_monitor_cli`,
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/artifact.py, specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/monitor/autofix_run.py, specfuse/loop/lint_monitoring.py, tests/test_security_sensitive_oracle.py, tests/test_lint_monitoring_sensitivity.py

### T02#1

- **criterion:** Red first: `tests/test_security_sensitive_fix_path.py::AutofixRefusedTest::test_dial_on_declines_when_config_marks_check_sensitive`
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/autofix.py, specfuse/monitor/autofix_run.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/bugs.py, specfuse/agent/run.py, tests/test_security_sensitive_fix_path.py

### T02#2

- **criterion:** `AutofixRefusedTest`: `decide(..., sensitive=True)` returns `DECLINE` / `security_sensitive`
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/autofix.py, specfuse/monitor/autofix_run.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/bugs.py, specfuse/agent/run.py, tests/test_security_sensitive_fix_path.py

### T02#3

- **criterion:** `ProviderRefusalReportedTest`: `FindingsAutofixProvider.advertise` returns no item for a
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/autofix.py, specfuse/monitor/autofix_run.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/bugs.py, specfuse/agent/run.py, tests/test_security_sensitive_fix_path.py

### T02#4

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_security_sensitive_oracle`,
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/monitor/autofix.py, specfuse/monitor/autofix_run.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/bugs.py, specfuse/agent/run.py, tests/test_security_sensitive_fix_path.py

### T03#1

- **criterion:** Red first: `tests/test_security_sensitive_diagnosis.py::AutoDiagnosisOffTest::test_sensitive_finding_not_advertised_under_auto`
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/run.py, tests/test_security_sensitive_diagnosis.py

### T03#2

- **criterion:** `AutoDiagnosisOffTest`: with `diagnose: auto`, a sensitive finding with no diagnosis, and one
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/run.py, tests/test_security_sensitive_diagnosis.py

### T03#3

- **criterion:** `RediagnoseRefusedTest`: a sensitive finding labelled `rediagnose` without permission, under
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/run.py, tests/test_security_sensitive_diagnosis.py

### T03#4

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_security_sensitive_oracle`,
- **state:** `unverified`
- **covers:** specfuse/monitor/sensitivity.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/run.py, tests/test_security_sensitive_diagnosis.py

### T04#1

- **criterion:** Red first: `tests/test_security_sensitive_filing.py::PublicRepoRefusedTest::test_unreadable_visibility_refuses`
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/loop/lint_monitoring.py, specfuse/loop/labels.py, tests/test_security_sensitive_filing.py, tests/test_lint_monitoring_sensitivity.py

### T04#2

- **criterion:** `PublicRepoRefusedTest`: a `gh repo view` exiting non-zero, or printing unparseable JSON, files
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/loop/lint_monitoring.py, specfuse/loop/labels.py, tests/test_security_sensitive_filing.py, tests/test_lint_monitoring_sensitivity.py

### T04#3

- **criterion:** `SecurityLabelTest`: an `ensure_label("security")` failure files nothing for that finding and is
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/loop/lint_monitoring.py, specfuse/loop/labels.py, tests/test_security_sensitive_filing.py, tests/test_lint_monitoring_sensitivity.py

### T04#4

- **criterion:** `tests/test_lint_monitoring_sensitivity.py` gains `CompanionKeysTest`: each companion key
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/loop/lint_monitoring.py, specfuse/loop/labels.py, tests/test_security_sensitive_filing.py, tests/test_lint_monitoring_sensitivity.py

### T04#5

- **criterion:** The tests above pass, and so do, by name: `tests.test_security_sensitive_oracle`,
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, specfuse/loop/lint_monitoring.py, specfuse/loop/labels.py, tests/test_security_sensitive_filing.py, tests/test_lint_monitoring_sensitivity.py

### T05#1

- **criterion:** Red first: `tests/test_security_sensitive_docs.py::SecuritySensitiveDocsTest::test_schema_doc_names_every_key`
- **state:** `unverified`
- **covers:** docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, docs/concepts/monitoring-to-fix.md, specfuse/loop/data/docs/concepts/monitoring-to-fix.md, docs/concepts/monitoring-runners.md, specfuse/loop/data/docs/concepts/monitoring-runners.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_security_sensitive_docs.py

### T05#2

- **criterion:** `SecuritySensitiveDocsTest` asserts: the schema doc names the four keys and `security`; the
- **state:** `unverified`
- **covers:** docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, docs/concepts/monitoring-to-fix.md, specfuse/loop/data/docs/concepts/monitoring-to-fix.md, docs/concepts/monitoring-runners.md, specfuse/loop/data/docs/concepts/monitoring-runners.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_security_sensitive_docs.py

### T05#3

- **criterion:** The test in criterion 1 passes, and so do, by name: `tests.test_scaffold_data_in_sync`,
- **state:** `unverified`
- **covers:** docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, docs/concepts/monitoring-to-fix.md, specfuse/loop/data/docs/concepts/monitoring-to-fix.md, docs/concepts/monitoring-runners.md, specfuse/loop/data/docs/concepts/monitoring-runners.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_security_sensitive_docs.py
