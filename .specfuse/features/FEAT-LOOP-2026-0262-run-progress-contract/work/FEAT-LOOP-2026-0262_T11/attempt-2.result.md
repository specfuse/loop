```result
status: done
produces_amended:
  - path: tests/test_herdr.py
    reason: New hint tests live in tests/test_progress_push_contract.py::TestHerdrWithoutTty (spec's acceptance 1). Acceptance 3 requires test_herdr.py's existing tests pass unedited, and they do, so no edit is needed.
verification: python3 -m unittest tests.test_progress_push_contract tests.test_herdr tests.test_run_progress tests.test_scaffold_data_in_sync -b — Ran 83 tests, OK (run unsandboxed)
```
