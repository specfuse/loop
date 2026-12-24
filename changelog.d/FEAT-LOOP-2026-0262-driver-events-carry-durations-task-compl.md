---
class: added
trace: FEAT-LOOP-2026-0262
---
Driver events carry durations: `task_completed` has `wall_seconds`, from the unit's first dispatch (retries and driver restarts included; a re-arm restarts the clock) to completion, and `broad_run_result` and `judged` have `duration_seconds`. Additive only; every other payload field is unchanged. (#3836)
