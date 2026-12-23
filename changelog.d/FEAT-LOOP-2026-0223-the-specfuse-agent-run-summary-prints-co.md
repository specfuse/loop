---
class: added
trace: FEAT-LOOP-2026-0223
---
The `specfuse-agent` run summary prints `cost spent: $X.XX`, the run's summed session cost in dollars, next to `tokens spent:`; `RunSummary` gains `cost_spent_usd` and `ActionOutcome` gains `cost_usd`. A run that overshoots a dollar cap by one item shows the real total, not the cap. (#3730)
