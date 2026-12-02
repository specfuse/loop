---
class: added
trace: FEAT-LOOP-2026-0105
---
A parallel batch ends with a parallel_batch_finished event recording its members, each member's outcome, wall_seconds and sum_session_seconds, so a run's own events.jsonl shows the time the batch saved.
