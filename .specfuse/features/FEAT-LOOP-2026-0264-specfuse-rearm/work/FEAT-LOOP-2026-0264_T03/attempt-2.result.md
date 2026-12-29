```result
status: done
produces_amended:
  - path: tests/test_rearm_refusals.py
    reason: its refusal cases exit before the lint step, so its fixtures needed no lint-clean change. All of its tests pass unchanged against the new rearm.py (`python3 -m unittest tests.test_rearm_close_gate tests.test_rearm_refusals tests.test_rearm_oracle tests.test_rearm_clears_close_verdict -b` gives 28 tests, OK).
```
