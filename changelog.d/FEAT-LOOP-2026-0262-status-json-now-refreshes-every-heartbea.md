---
class: added
trace: FEAT-LOOP-2026-0262
---
STATUS.json now refreshes every `heartbeat_seconds` for the whole run, not only during an attempt: `updated_at` keeps moving through broad runs, judge sessions, closes and batch waits, and a new `activity` key says which (`attempt`, `broad_run`, `judge`, `close`, `batch_wait` or `between`) beside the unchanged `phase`. A coordinator can now tell a long broad run from a dead driver: the driver is dead when `updated_at` is older than 3 × `heartbeat_seconds`, `pid` is gone on `host`, and `phase` is not `stopped`. (#3836)
