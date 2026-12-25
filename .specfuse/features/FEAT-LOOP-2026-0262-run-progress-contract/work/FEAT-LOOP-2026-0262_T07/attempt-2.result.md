```result
status: done
summary: eta.py, STATUS.json eta, scripts/eta_backtest.py, docs, watch ETA display and tests are in. This attempt added two watch-line tests to tests/test_run_progress.py, the missing produces path. AC5 command ran unsandboxed: 150 tests OK.
notes: |
  Backtest, python3 scripts/eta_backtest.py, interval basis:
    points: 617
    median actual/estimate: 0.88 (inside the 0.8–1.25 gate)
    25th percentile: 0.56
    75th percentile: 1.46
    coverage of adopted [0.56, 1.46]: 50%
  wall_seconds basis (gate 1, on task_completed): insufficient (n=2).
  ETA_LOW=0.56, ETA_HIGH=1.46 (hub's were 0.66 / 1.44).
  No escalation trigger fired: the median is within 0.8–1.25, and wall_seconds has under 30 points.
  The first AC5 run, inside the sandbox, failed on a session-env write deny. The unsandboxed rerun passed.
  I did not run the narrow tier through `specfuse run --show-narrow`. That command printed `python3 -m unittest tests.test_eta tests.test_status_plan_contract tests.test_parallel_dispatch_oracle tests.test_run_progress -v -b`, which is a subset of AC5's command, and I ran only AC5's command.
```
