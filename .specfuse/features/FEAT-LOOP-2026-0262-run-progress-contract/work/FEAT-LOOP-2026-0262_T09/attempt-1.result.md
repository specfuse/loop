```result
status: complete
summary: Added `escalation.event_command`. A new module `specfuse/loop/progress_events.py` queues `unit_started`, `retry`, `unit_completed`, `unit_blocked`, `gate_reached` and `stop` from progress and driver hooks, and one background thread runs the command as an argument list with `SPECFUSE_*` variables copied from the run's `halt_at`; validation, registry entry, docs (both packaged copies) and the example file are updated.
forward_note: Where each event hooks — unit_started/retry in progress.begin_attempt; unit_completed right after task_completed is flushed in run(); unit_blocked at two sites, Backend.set_wu (status written blocked_human/blocked) and loop.flush_events (a human_escalation naming a unit by correlation id or next_wu_id), sent once per unit per attempt (progress._Run.blocked_sent); gate_reached right after backend.set_gate(gate, "awaiting_review"), whose refresh_outlook has already run; stop in progress.notify_stop, queued before the webhook, with progress_events.drain(2*EVENT_TIMEOUT_SECONDS) as notify_stop's last call. TestReportOnly lives in tests/test_status_contract.py, which is outside produces:, so the progress_events import scan (with a positive control) is tests/test_progress_events.py::TestReportOnly, reusing VERDICT_MODULES; test_status_contract.py is unedited. The tests that run the driver need to run outside the sandbox (its preflight writes ~/.claude/session-env).
files_changed:
  - specfuse/loop/progress_events.py
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - specfuse/loop/agent_policy.py
  - specfuse/loop/arm_eval.py
  - .specfuse/agent-policy.yml.example
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - docs/getting-started.md
  - specfuse/loop/data/docs/getting-started.md
  - tests/test_progress_events.py
  - tests/test_progress_push_contract.py
  - tests/test_agent_policy_schema.py
acceptance_criteria:
  - text: Every event through the real driver (TestEventCommand drives loop.main(); unit_started/unit_completed per unit, gate_reached GATE=2, stop awaiting_review; retry with ATTEMPT=2; _blocked_session gives unit_blocked then stop halted)
    met: true
    evidence: tests.test_progress_push_contract.TestEventCommand (skip removed) — test_passing_gate_sequence_and_halt_at, test_retry_carries_attempt_two, test_blocked_unit_then_halted_stop pass on write_three_gate_feature (review) through loop.main() over real run().
  - text: halt_at, not a copy (env equals STATUS.json halt_at in-session and right after the gate write; patched stop_rules.next_stop moves SPECFUSE_HALT_KIND; AST scan for no stop_rules import and no status literal comparison, with a positive control)
    met: true
    evidence: test_passing_gate_sequence_and_halt_at compares each unit_started env with STATUS.json read by the stub session, and gate_reached with STATUS.json read right after Backend.set_gate (values matched, no block needed); test_halt_kind_follows_a_patched_next_stop (budget, units_left 5); test_no_stop_rules_import_and_no_status_literal uses _literal_comparisons; test_the_scans_flag_a_planted_import_and_comparison is the positive control.
  - text: Never fails, never slows (exit 3 / missing / hung command leave run() rc and events.jsonl shape unchanged; emit under 50 ms while a command runs; hung command killed and next event runs; coalescing rules each tested; drain within bound with a hung command)
    met: true
    evidence: tests.test_progress_events — TestNeverChangesARun.test_failing_missing_and_hung_commands, TestNeverSlows (emit_returns_fast, no process on the caller thread, failures logged with exception type or exit code only, hung command killed with the real runner), TestCoalescing (5 tests), TestDrain (fake clock checks the T+1 per event and 2T totals, plus a real-time hung case) — 24 tests OK.
  - text: Validation (string event_command accepted, non-string reported; key-ownership test passes unedited)
    met: true
    evidence: tests.test_agent_policy_schema test_event_command_string_is_valid / test_event_command_non_string_is_error; tests.test_agent_policy_key_ownership passes unedited (no top-level key added); the agent-policy-example-lint gate exits 0.
  - text: Existing behaviour unchanged (test_run_progress incl. TestStopNotification and test_notify pass unedited; notify_command once, at stop only)
    met: true
    evidence: Narrow tier `python3 -m unittest tests.test_agent_policy_key_ownership tests.test_agent_policy_schema tests.test_caller_check_ratchet tests.test_judge_path_registry tests.test_notify tests.test_progress_events tests.test_progress_push_contract tests.test_run_progress tests.test_scaffold_data_in_sync tests.test_status_contract tests.test_status_plan_contract -b` passes 198 tests (2 skipped, owned by T10/T11); tests.test_halt_decisions_pinned and tests.test_stop_rules pass unedited; ruff, changelog-fragments, event-type, roadmap-link, arm-sweep and monitoring-lint gates exit 0.
```
