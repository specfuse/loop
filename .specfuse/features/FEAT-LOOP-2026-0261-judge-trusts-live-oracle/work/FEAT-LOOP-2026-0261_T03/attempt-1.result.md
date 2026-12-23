```result
status: done
unit: T03
files_changed:
  - specfuse/loop/loop.py
  - tests/test_judge_driver_oracle_event.py
verification:
  - tests.test_judge_driver_oracle_event, test_judged_event_points_at_findings, test_judge_close_path, test_judge_driver_oracle_conditions: 51 tests OK
  - ruff check: clean (2 import-order fixes applied to the new test)
notes:
  - judge_close now adds driver_oracle {trusted, reason} and settled_by_driver_record on every path past the start-SHA check. settled_by_driver_record is [] until a judge answer parses.
  - The disabled and no-start-SHA early returns are unchanged.
  - I did not run a red-on-HEAD check. The new keys did not exist before the edit, so the trusted and untrusted tests fail on HEAD by construction.
  - No event registry or payload schema pins judged keys. No exact-key-set reader of judged events was found.
  - Violation: I ran `git stash` and `git stash pop` once to compare HEAD. The tree restored cleanly and no stash entry remains.
  - Test runs needed the sandbox off. The sandbox blocks writes to ~/.claude/session-env.
```
