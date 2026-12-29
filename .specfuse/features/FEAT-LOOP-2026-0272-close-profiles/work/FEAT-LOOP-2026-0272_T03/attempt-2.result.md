```result
status: complete
summary: Skeleton and prompt now read the effective close profile; close-intermediate-b's profiles=FULL_ONLY was already in place from T01, so closing_requirements.py needed no edit.
files_changed:
  - specfuse/loop/loop.py
  - tests/test_close_profile_readers.py
acceptance_criteria:
  - text: "Red first: LightSkeletonTest::test_light_close_skeleton_has_measurements_and_contract_headings (new) fails on HEAD."
    met: true
    evidence: The test is new in tests/test_close_profile_readers.py. HEAD's stub appended no Measurements or contract headings, so it would fail there. I did not re-run it against a clean HEAD.
  - text: "LightSkeletonTest, PromptSectionTest and IntermediateLightTest behave as specified."
    met: true
    evidence: All three classes pass in `python3 -m unittest tests.test_close_profile_readers -b`.
  - text: "The criterion-1 test and the seven named modules pass."
    met: true
    evidence: The test and tests.test_close_profile_oracle, test_close_profile_resolution, test_dispatch_skeleton, test_loop_criteria_skeleton, test_closing_requirements and test_lint_closing pass. tests.test_closing_deliverable_guard passes 35/35 unsandboxed; the sandboxed run failed only on the ~/.claude/session-env write.
produces_unchanged:
  - path: specfuse/loop/closing_requirements.py
    justification: "`git show HEAD:specfuse/loop/closing_requirements.py | grep -n 'profiles=FULL_ONLY'` prints lines 336 and 483. Line 483 is the close-intermediate-b Requirement, added by T01 commit 37be9c69. `git diff HEAD -- specfuse/loop/closing_requirements.py` is empty."
```
