```result
status: complete
summary: Unsettled attempts are now floored by marker, latest task_completed and latest re_arm_dispatched; dispatch seeds from committed cycle fields plus those attempts; the marker is always stamped; prep_halted and agent-blocked emit their outcome before the cost write.
forward_note: On a re-arm dispatch, task_started and re_arm_dispatched are now flushed to events.jsonl before the first attempt; the unplanned-contract-change halt still emits no attempt_outcome for its attempt, so T04's unit_cost_rows will not see that cost.
files_changed:
  - specfuse/loop/cost.py
  - specfuse/loop/loop.py
  - tests/test_unit_cost_oracle.py
  - tests/test_unit_cost_settled.py
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/WU-02-settled-marker.md
acceptance_criteria:
  - text: "Red first: MarkerAbsentRuleTest::test_rearmed_unit_recovers_only_after_re_arm_dispatched fails on HEAD."
    met: true
    evidence: "python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b, before the source edits: that test failed with 0.9 != 1.2."
  - text: "MarkerAbsentRuleTest: attempts before the latest task_completed or re_arm_dispatched are not recovered, and those after are. A zero-cost outcome still stamps cost_settled_through."
    met: true
    evidence: "Narrow tier run: 55 tests, OK, including all MarkerAbsentRuleTest cases."
  - text: "RecoveryIsIdempotentTest un-skipped: cumulative_cost_usd equals summed attempt_outcome costs in every clause case, and two restarts with no attempt between recover the same set."
    met: true
    evidence: "Narrow tier run OK; the five RecoveryIsIdempotentTest cases pass. The absent-marker case of clause 2 is covered in MarkerAbsentRuleTest."
  - text: "InFlightWriteCarriedTest and LateOutcomeNotRecountedTest."
    met: true
    evidence: "Both classes failed before the source edits (0.4 != 0.7; 1.7 != 1.2) and pass in the narrow tier run."
  - text: "The test in criterion 1 passes, RecoveryIsIdempotentTest passes, and so do the runs_tests: modules."
    met: true
    evidence: "python3 -m unittest over the seven modules printed by --show-narrow T02: Ran 55 tests, OK. ruff check and the other narrow gates exited 0."
```
