```result
status: done
produces_amended:
  - path: tests/test_run_progress.py
    reason: TestWatchJson lives in tests/test_progress_push_contract.py. The text --watch output is unchanged, so the existing TestWatch cases in test_run_progress.py pass unedited and need no edit.
notes: Modules matching the --watch grep, all run green - tests.test_run_progress, tests.test_progress_push_contract, tests.test_eta. Ran with tests.test_caller_check_ratchet, tests.test_scaffold_data_in_sync and tests.test_status_contract - 104 tests OK, skipped=1 (T11-owned placeholder).
```
