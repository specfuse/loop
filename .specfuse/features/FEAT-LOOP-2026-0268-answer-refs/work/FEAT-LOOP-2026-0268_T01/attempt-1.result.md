```result
status: complete
summary: Added answer_refs.py with lint_answer_refs, called from lint() for INIT- features only; it resolves each re_arm_history answer_ref via `specfuse pm answer show` and errors when the reference is malformed, unresolved, or the reason is not byte-equal to answer.text.
forward_note: lint_answer_refs runs from the lint() wrapper, not _lint_impl, so early returns there cannot skip it. It silently skips resolution when SPECFUSE_ORCH_STATE is unset or the specfuse command fails other than exit 2. T02 must replace those silent skips with the note line. Standing references are skipped in T01 (T03). The fake `specfuse` in tests exits 64 on a wrong state-root, so tests also pin the argument shape.
files_changed:
  - specfuse/loop/answer_refs.py
  - specfuse/loop/lint_plan.py
  - specfuse/loop/arm_eval.py
  - tests/test_answer_refs.py
acceptance_criteria:
  - text: "Red first: tests/test_answer_refs.py (new) uses a fake specfuse executable on PATH that answers `pm answer show --ref R --json --state-root S` from a JSON file named by an env var and exits 2 for an unknown R"
    met: true
    evidence: "_Base.setUp writes the fake and sets PATH, FAKE_ANSWERS and FAKE_EXPECT_STATE. The module did not exist before this change, so it could not pass on HEAD. I did not run it against HEAD."
  - text: "ScopeTest: a FEAT- feature with an unresolvable answer_ref gives no new error; the same entry in INIT-2026-0001/F01 is an error naming the unit file, re_arm_history[0].answer_ref and the reference"
    met: true
    evidence: "ScopeTest.test_standalone_feature_is_exempt and test_orchestrated_feature_checks_unresolved_ref pass"
  - text: "NeedsHumanTest: equal reason passes; one character changed is an error naming the field and the reference"
    met: true
    evidence: "NeedsHumanTest.test_equal_text_passes and test_one_character_changed_is_an_error pass; test_malformed_reference_is_an_error also added"
  - text: "python3 -m unittest tests.test_answer_refs tests.test_judge_path_registry -b passes, and so does tests.test_lint_plan if present"
    met: true
    evidence: "Ran 17 tests OK. tests.test_lint_plan does not exist; I ran tests.test_lint_plan_errors and tests.test_lint_plan_contract_fields instead (27 tests OK)."
```
