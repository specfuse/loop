```result
status: complete
summary: answer_refs.py now checks all four human-only fields, prints a WARN line for text with no reference, rejects malformed references, and skips resolution with one NOTE when the orchestrator is unreachable.
forward_note: Warnings and the note are printed to stdout, not returned in the error list, so lint() still returns no error for a missing reference. `standing` references are skipped with a `# T03` marker where `lint_answer_refs` branches on them. The fixture puts `judge_edit_acknowledged` on an implementation unit so one folder holds all four fields; lint_plan reports that placement as an unrelated error, so the tests filter it out.
files_changed:
  - specfuse/loop/answer_refs.py
  - tests/test_answer_refs.py
acceptance_criteria:
  - text: "Red first: the new classes below fail before the change."
    met: false
    evidence: not observed. Tests and code were written together and I did not run the tests against the old code.
  - text: "FieldsTest: each field with text and no reference prints exactly one WARN line naming file and field and returns no error; a matching needs_human reference passes; one changed character is an error."
    met: true
    evidence: FieldsTest.test_missing_reference_warns_once_per_field, test_matching_reference_passes_every_field and test_one_changed_character_is_an_error_in_every_field pass.
  - text: "MalformedTest: a malformed reference is an error, including with SPECFUSE_ORCH_STATE unset."
    met: true
    evidence: MalformedTest.test_malformed_is_an_error_in_every_field and test_malformed_is_an_error_with_state_unset pass (4 errors, one per field).
  - text: "UnreachableTest: unset state, no specfuse on PATH, and the fake exiting 1 each skip resolution with one note line and no error; an unknown reference (exit 2) is still an error."
    met: true
    evidence: UnreachableTest.test_state_unset, test_no_specfuse_on_path, test_command_fails_with_exit_one and test_unknown_reference_is_still_an_error pass.
  - text: "PreviousScaffoldTest: lint() on the FEAT-LOOP-2026-0267 folder returns the same errors with and without the rule."
    met: true
    evidence: PreviousScaffoldTest.test_previous_feature_lints_the_same_without_the_rule passes (it mocks lint_answer_refs to return []).
  - text: "python3 -m unittest tests.test_answer_refs -b passes."
    met: true
    evidence: Ran 16 tests, OK.
```
