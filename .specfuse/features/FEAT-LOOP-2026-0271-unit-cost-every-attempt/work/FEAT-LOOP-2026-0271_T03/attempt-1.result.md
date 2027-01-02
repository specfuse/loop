```result
status: complete
summary: attempt_outcome now carries usage_partial and usage_partial_reason (no_envelope, no_total_cost, tokens_not_running_total), and events_stats.collect leaves cost-unread attempts out of passing costs and waste, counting them as cost_unread.
forward_note: A passed or failed attempt can now have a usage dict holding only the two marker keys (no cost or token keys), so read cost and tokens with .get; T04 can read the reason from the attempt_outcome payload's usage_partial_reason.
files_changed:
  - specfuse/loop/loop.py
  - specfuse/loop/events_stats.py
  - tests/test_unit_cost_oracle.py
  - tests/test_usage_partial.py
acceptance_criteria:
  - text: "Red first: tests/test_usage_partial.py::UsagePartialReasonTest::test_non_json_session_output_marks_no_envelope (new) fails on HEAD."
    met: true
    evidence: "python3 -m unittest of that test, run before any source edit: FAILED (failures=1), 'AssertionError: None is not True'."
  - text: "UsagePartialReasonTest: each reason fires on its input; not on a complete envelope, a modelUsage sum at most 2x, or cost tracking off. TestParseClaudeJsonOutput passes unchanged."
    met: true
    evidence: "Narrow-tier unittest run (tests.test_usage_partial, tests.test_cost_tracking and the other selected modules): Ran 126 tests, OK; tests/test_cost_tracking.py not edited."
  - text: "EventsStatsCostUnreadTest: a passed no_envelope attempt is left out of the median and counted in cost_unread; a passed tokens_not_running_total attempt is kept."
    met: true
    evidence: "Same run: Ran 126 tests, OK; these tests failed before the edit (e.g. '[2.0, 0.0] != [2.0]')."
  - text: "The test in criterion 1 passes, PartialUsageMarkedTest passes, and so do the runs_tests: modules."
    met: true
    evidence: "Same run, outside the sandbox: Ran 126 tests, OK. ruff check, changelog_fragments check, both agent-policy lints, event_type_gate, roadmap_link_gate, arm_sweep_gate and lint_monitoring all rc=0."
```
