---
class: added
trace: FEAT-LOOP-2026-0105
---
A batched session whose diff does not apply onto the moved HEAD writes an attempt_outcome with outcome parallel_apply_conflict carrying the session's cost, leaves the main tree untouched, and runs that unit serially once without counting an attempt against max_attempts.
