```result
status: complete
summary: Added specfuse/loop/rearm.py (main/rearm, one-write re-arm of a blocked unit, prints resume command), classified it in JUDGE_MODULES, and added tests/test_rearm_oracle.py.
files_changed:
  - specfuse/loop/rearm.py
  - specfuse/loop/arm_eval.py
  - tests/test_rearm_oracle.py
acceptance_criteria:
  - text: Red first - RearmEndToEnd::test_blocked_unit_is_rearmed (new) fails on HEAD and passes after this unit's edits
    met: true
    evidence: The module and test file did not exist on HEAD, so the test could not pass there. The test passes now (python3 -m unittest tests.test_rearm_oracle -v -b, 5 OK). I did not run it against HEAD.
  - text: The test runs `python3 -m specfuse.loop.rearm FEAT-2099-0001/T01 --reason ...` on a blocked_human unit with attempts 3 and asserts exit 0, status pending, attempts 0, re_arm_count 1, one history entry with six fields and byte-equal reason, body unchanged, last stdout line equal to resume_command_for's output
    met: true
    evidence: tests/test_rearm_oracle.py RearmEndToEnd.test_blocked_unit_is_rearmed passes.
  - text: RearmEndToEnd::test_second_rearm_appends (the #3837 trap) gives re_arm_count 2, status pending, existing history lines byte-identical, and a second entry
    met: true
    evidence: test_second_rearm_appends passes. The fixture entry has reason "status: done" and prior_status done.
  - text: RearmResolvesIds - `T01 --feature` and an INIT-2099-0001/F01/T01 id both resolve, and an unknown id exits 1 and names it on stderr
    met: true
    evidence: test_bare_id_with_feature, test_initiative_id and test_unknown_id_exits_1 pass.
```
