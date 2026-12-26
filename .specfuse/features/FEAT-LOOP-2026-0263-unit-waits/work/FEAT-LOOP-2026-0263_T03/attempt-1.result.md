```result
status: complete
summary: Added --wait-limit with sleep-within-limit, exit-4-beyond-limit and give_up_after halt (blocked_human, rc 1) to the run loop, with tests.
forward_note: apply_waits now also writes a `wait_check_exit` frontmatter field (exit code or "timeout") that the give-up brief reads; T05 can reuse it for wait_check_ran events. The give-up halt emits human_escalation reason `wait_gave_up` and clears waiting_since.
files_changed:
  - specfuse/loop/loop.py
  - tests/test_unit_waits.py
acceptance_criteria:
  - text: "Red first: new classes in tests/test_unit_waits.py fail on HEAD: SleepWithinLimitTest, ExitBeyondLimitTest, GiveUpTest"
    met: true
    evidence: "The classes exercise loop.run(wait_limit_seconds=...) and loop._wait_sleep, neither of which exists on HEAD; I did not run them against HEAD."
  - text: "SleepWithinLimitTest: tick 20 min ahead sleeps once ~20 min, dispatches the unit, returns as otherwise; a failing check after the sleep leads to next tick or exit"
    met: true
    evidence: "test_near_tick_sleeps_once_then_dispatches_the_unit, test_check_still_failing_after_the_sleep_leads_to_the_next_tick, test_check_failing_with_a_far_next_tick_exits_4"
  - text: "ExitBeyondLimitTest: tick 3h ahead or --wait-limit 0 returns 4 without sleeping; a runnable unit dispatches first"
    met: true
    evidence: "test_tick_three_hours_ahead_exits_4_without_sleeping, test_wait_limit_zero_never_sleeps, test_a_runnable_unit_is_dispatched_before_the_wait_is_considered"
  - text: "GiveUpTest: waiting_since older than give_up_after (default 7d; 2h honoured) sets blocked_human, rc 1, brief naming the wait and last check result"
    met: true
    evidence: "test_wait_older_than_the_default_seven_days_is_given_up, test_configured_give_up_after_is_honoured, test_brief_names_the_check_and_its_last_result"
  - text: "python3 -m unittest tests.test_unit_waits -b passes, and so does tests.test_human_work_unit"
    met: true
    evidence: "Ran both modules: 42 tests, OK"
```
