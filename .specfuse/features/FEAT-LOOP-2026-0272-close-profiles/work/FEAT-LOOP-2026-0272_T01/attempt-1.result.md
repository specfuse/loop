```result
status: complete
summary: Added close_profile.effective_close_profile, Requirement.profiles, requirements_for(wu_type, profile), and profile-aware lint --closing and assert_closing_deliverables; oracle test now green.
forward_note: requirement_profiles(wu_type, enforced_by) is the guard-side filter; declared_close_profile(plan_fm) already handles the explicit key (invalid value falls to full) so T02 only needs lint_plan validation and the CLI.
files_changed:
  - specfuse/loop/close_profile.py
  - specfuse/loop/closing_requirements.py
  - specfuse/loop/lint_closing.py
  - specfuse/loop/loop.py
  - specfuse/loop/arm_eval.py
  - tests/test_close_profile_oracle.py
acceptance_criteria:
  - text: "Red first: LightCloseEndToEndTest::test_adopted_close_without_lesson_passes fails on HEAD"
    met: true
    evidence: "HEAD has no specfuse.loop.close_profile, so the test module fails to import; the standalone variant confirms close-b is the only blocker"
  - text: "LightCloseEndToEndTest builds an adopted feature and asserts main_closing == 0 and assert_closing_deliverables == (True, '')"
    met: true
    evidence: "python3 -m unittest tests.test_close_profile_oracle -v -b: test_adopted_close_without_lesson_passes ok"
  - text: "Standalone close and adopted close with replan fail naming close-b; effective_close_profile returns full with an off-plan reason"
    met: true
    evidence: "test_standalone_close_without_lesson_fails_naming_close_b and test_adopted_off_plan_close_is_held_to_full ok (lint rc 1 naming close-b, guard names assert_learnings_appended_or_noop, reason names reflection_required)"
  - text: "Oracle test and tests.test_closing_requirements, test_lint_closing, test_closing_deliverable_guard, test_conditional_reflection, test_closing_guard_contracts, test_judge_path_registry pass"
    met: true
    evidence: "python3 -m unittest on all seven modules (unsandboxed): Ran 85 tests, OK; ruff check specfuse .specfuse/scripts tests scripts: All checks passed; python3 -c 'from specfuse.loop.close_profile import effective_close_profile' exit 0"
```
