```result
status: complete
summary: Terminal close prompt now carries a driver-verification record section (fresh/reused, ran_at, ok, gates, cite-not-re-run), and the judge prompt gets an optional verification-runs section with a byte-identical None path.
files_changed:
  - specfuse/loop/loop.py
  - specfuse/loop/judge.py
  - tests/test_close_suite_told.py
  - tests/test_close_profile_readers.py
acceptance_criteria:
  - text: "test_terminal_close_prompt_names_both_records (new) fails on HEAD"
    met: true
    evidence: "New test file; format_verification_record_section and the section did not exist at HEAD, so the test cannot pass there. Not run against HEAD: no git access in this session."
  - text: "ClosePromptSectionTest: terminal close body names both records, `reused`, and the cite-not-re-run instruction under full and light; close-intermediate and implementation get none. JudgeBundleTest: section when passed, equals HEAD render when not"
    met: true
    evidence: "tests.test_close_suite_told — test_terminal_close_prompt_names_both_records, test_light_profile_close_gets_the_section_too, test_intermediate_and_implementation_units_get_no_section, test_prompt_carries_the_section_when_records_are_passed, test_prompt_without_records_equals_the_plain_render, test_section_adds_no_numbered_rule"
  - text: "The criterion 1 test passes, and so do the runs_tests: modules"
    met: true
    evidence: "python3 -m unittest on caller_check_ratchet, close_profile_readers, close_suite_oracle, close_suite_told, judge_close_path, judge_driver_oracle, judge_module, judge_sees_dropped_produces: Ran 87 tests, OK (unsandboxed); ruff check specfuse tests: All checks passed"
```
