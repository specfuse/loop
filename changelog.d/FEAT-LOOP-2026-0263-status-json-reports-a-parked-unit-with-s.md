---
class: added
trace: FEAT-LOOP-2026-0263
---
STATUS.json reports a parked unit with `status: waiting` plus `waits_on` (`not_before` and/or `check`) and `resume_at` in `plan`; `halt_at.kind` is `waiting` and `stop_reason` is `waiting` after return code 4. Herdr reads that stop reason as `idle`, not `blocked`, and `eta` handles the new kind. `docs/status-file.md` documents each of these.
