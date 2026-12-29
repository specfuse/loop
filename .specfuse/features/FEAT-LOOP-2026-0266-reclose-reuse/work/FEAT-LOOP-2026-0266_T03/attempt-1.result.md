```result
status: complete
summary: Skips of the broad run and the close suite now emit `broad_run_reused` and `close_suite_reused`, each naming the result event it reuses. A red close suite halts the gate through the new `format_close_suite_failure` brief.
forward_note: `broad_run_result` and `close_suite_result` now carry `gate_set`, which the reuse scan matches on. A log written before this unit has no such event, so its reuse event reports `reused_event: null`.
files_changed:
  - specfuse/loop/loop.py
  - specfuse/loop/progress.py
  - specfuse/loop/data/schemas/driver-event.schema.json
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_close_suite_events.py
  - tests/test_close_suite_oracle.py
acceptance_criteria:
  - text: "Red first: ReuseEventTest::test_close_suite_reuse_names_the_result_it_reuses (new) fails on HEAD."
    met: true
    evidence: "Ran before any loop.py change. It failed with `AssertionError: 0 != 1 : []` on the `close_suite_reused` count."
  - text: "ReuseEventTest: a second pre_close_verification at the same key emits one close_suite_reused and one broad_run_reused, each with reused_event.timestamp equal to the first call's result event, and no result event."
    met: true
    evidence: "ReuseEventTest.test_close_suite_reuse_names_the_result_it_reuses and test_broad_run_reuse_names_the_result_it_reuses pass. test_reuse_with_no_result_event_names_null covers the empty-log case."
  - text: "RedCloseSuiteTest: a failing close gate returns non-zero, leaves the gate awaiting_review, the close undispatched and un-auto-closed, charges no unit, emits close_suite_gate_failure, the message contains all six _PART_HEADINGS, and the next call after the fix re-runs the gate."
    met: true
    evidence: "RedCloseSuiteTest.test_failing_close_gate_halts_before_the_close passes. It checks the exit code, gate status, close `attempts` 0 and not done, no close attempt_outcome, T01 `attempts` 1 and all six headings. It then flips a marker file and confirms the counter goes from 1 to 2."
  - text: "ReCloseTest asserts the close_suite_reused event on its .specfuse/-only case; earlier classes still pass."
    met: true
    evidence: "tests/test_close_suite_oracle.py::ReCloseTest now asserts one `close_suite_reused` event, and the whole module passes."
  - text: "The criterion-1 test passes, and so do the runs_tests: modules."
    met: true
    evidence: "The narrow tier from `specfuse run --show-narrow T03` ran unsandboxed: 76 tests OK across the 8 modules. The sandbox blocks `~/.claude/session-env`, so the first sandboxed run errored. `ruff check`, `changelog_fragments check` and `event_type_gate.py` are clean. I did not run the bats gates or the other `.specfuse/scripts` gates."
```
