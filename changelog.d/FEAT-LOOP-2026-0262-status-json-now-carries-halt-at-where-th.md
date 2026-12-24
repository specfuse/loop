---
class: added
trace: FEAT-LOOP-2026-0262
---
STATUS.json now carries `halt_at`: where this `specfuse run` stops if every remaining unit passes, as `{gate, kind, unit, units_left, arms_next, needs_person, reason}` with `kind` one of `arm`, `human`, `budget`, `blocked`, `gate_end`, `done`. It is the answer of `specfuse/loop/stop_rules.py`, the same functions the driver now stops and arms with, so it cannot drift from the driver. It does not predict an attempt that escalates, a failing broad run, the driver-restart halt or the terminal judge-editing stop, and it covers this run only (one process runs one gate, even after an auto-arm). Known issue on this branch: while a unit's attempt runs, `halt_at` reads `blocked` for that unit; tracked for the feature's gate 3.
