```result
status: complete
summary: close and close-intermediate prompts now carry a Recorded cost section (per-unit attempts, recorded cost, plan, and each usage_partial attempt), built from the new cost.unit_cost_rows.
forward_note: loop.run-based tests fail in a sandboxed shell because ~/.claude/session-env is not writable; setting HOME to a temp directory lets them run.
files_changed:
  - specfuse/loop/cost.py
  - specfuse/loop/loop.py
  - tests/test_unit_cost_oracle.py
  - tests/test_close_recorded_cost.py
acceptance_criteria:
  - text: "Red first: RecordedCostSectionTest::test_close_prompt_names_partial_attempt (new) fails on HEAD."
    met: true
    evidence: "With only the prepare_unit_dispatch append removed (not a HEAD checkout), the test failed with AssertionError: '## Recorded cost' not found; loop.py was restored and confirmed identical with cmp."
  - text: "RecordedCostSectionTest: both units with counts and costs, partial attempt named, instruction held, same for close-intermediate, empty for implementation; unit_cost_rows returns the same figures."
    met: true
    evidence: "python3 -m unittest over the six selected modules with HOME=$TMPDIR/home: Ran 53 tests, OK."
  - text: "CloseToldRecordedCostTest (un-skipped): a terminal close dispatched through loop.run receives the section."
    met: true
    evidence: "test_terminal_close_prompt_carries_recorded_cost is in the same 53-test OK run."
  - text: "The criterion 1 test, CloseToldRecordedCostTest and the runs_tests modules pass."
    met: true
    evidence: "Same run, OK; ruff check specfuse .specfuse/scripts tests scripts: All checks passed; python3 -c 'from specfuse.loop.cost import unit_cost_rows' exited without error."
```
