```result
status: complete
summary: A gate failing with `listen EPERM` now ends the attempt as `could_not_run` / `sandbox`, uncharged, with `blocked_human` and a halt with `human_escalation` reason `could_not_run`.
files_changed:
  - specfuse/loop/loop.py
  - docs/methodology.md
  - tests/test_could_not_run.py
acceptance_criteria:
  - text: Red first - tests/test_could_not_run.py (new) fails on HEAD
    met: false
    evidence: The run on HEAD was in the sandbox, where all 5 tests errored on the session-env mkdir (PermissionError), so it did not show the feature's absence. Not re-run unsandboxed on HEAD.
  - text: OutcomeTest - EPERM gives could_not_run / sandbox; assertion failure still failed / tests
    met: true
    evidence: python3 -m unittest tests.test_could_not_run -v -b, unsandboxed, 5 tests OK
  - text: NotChargedTest - attempts unchanged, blocked_human, one dispatch, rc 1, human_escalation could_not_run
    met: true
    evidence: same run; NotChargedTest.test_attempt_given_back_unit_blocked_and_run_halts ok
  - text: BriefTest - halt names gate and marker, quotes the line, gives a re-run command
    met: true
    evidence: same run; BriefTest.test_halt_names_gate_and_marker_quotes_line_and_gives_command ok
  - text: The named test modules pass
    met: true
    evidence: python3 -m unittest tests.test_could_not_run tests.test_attempt_outcome_contract tests.test_cost_tracking tests.test_human_work_unit -b, unsandboxed, 24 tests OK; ruff check specfuse .specfuse/scripts tests scripts - all checks passed; changelog_fragments check and event_type_gate - ok
```
