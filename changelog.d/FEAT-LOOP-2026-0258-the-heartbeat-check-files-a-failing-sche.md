---
class: added
trace: FEAT-LOOP-2026-0258
---
The heartbeat check files a `failing-schedule` finding when a schedule reports `consecutiveFailures` at or above the target's limit (default 1, so it is on for any component already emitting that value).
