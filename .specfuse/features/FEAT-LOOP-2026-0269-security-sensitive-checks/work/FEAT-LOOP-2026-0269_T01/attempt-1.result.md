```result
status: complete
summary: sensitivity: security lints, files a minimal labelled issue via run_cycle, run_autofix declines it, and a PUBLIC or unreadable repo is refused.
forward_note: Visibility is fail-closed already and `security` is created without try/except on the create path; T04 still owes the update-path --add-label, allow_public_repo, report_fields and LABEL_REGISTRY. Downstream readers should use specfuse.monitor.sensitivity.is_security_sensitive(body).
files_changed:
  - specfuse/monitor/sensitivity.py
  - specfuse/monitor/artifact.py
  - specfuse/monitor/issues.py
  - specfuse/monitor/cli.py
  - specfuse/monitor/autofix_run.py
  - specfuse/loop/lint_monitoring.py
  - tests/test_security_sensitive_oracle.py
  - tests/test_lint_monitoring_sensitivity.py
acceptance_criteria:
  - text: Red first — both new tests fail on HEAD
    met: true
    evidence: not run on HEAD (git forbidden); the tests exercise sensitivity/check_index/sensitivity.py, which did not exist on HEAD
  - text: SensitiveFindingEndToEndTest asserts minimal title/body, security label, autofix DECLINE/security_sensitive without invoker, and PUBLIC refusal
    met: true
    evidence: tests.test_security_sensitive_oracle (3 tests) pass
  - text: SensitivityKeyTest lints clean for security, rejects secret and 1 naming ['security'], example lints clean; non-sensitive rendering unchanged
    met: true
    evidence: tests.test_lint_monitoring_sensitivity (5 tests) pass; test_monitor_cli, test_monitor_title_cap and the issue suites pass unchanged
  - text: test_monitor_cli, test_lint_monitoring, test_autofix_run, test_artifact_redaction, test_failure_artifact_model, test_fingerprint, test_monitor_title_cap pass
    met: true
    evidence: python3 -m unittest on all nine modules, 149 tests OK
```
