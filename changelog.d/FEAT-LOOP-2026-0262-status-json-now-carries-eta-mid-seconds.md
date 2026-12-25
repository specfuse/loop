---
class: added
trace: FEAT-LOOP-2026-0262
---
STATUS.json now carries `eta`: `{mid_seconds, lo_seconds, hi_seconds, to, basis, samples}`, an estimate of the time to `halt_at`, or `null` when fewer than three intervals exist, nothing is left to run, or the stop waits on a person (`arm`, `human`, `budget`, `blocked`). The range is the middle half measured on this repository's own history (`ETA_LOW` 0.56, `ETA_HIGH` 1.46, from `scripts/eta_backtest.py`), and `specfuse-loop --watch` shows it as `~42m (28m–60m) to gate 2`.
