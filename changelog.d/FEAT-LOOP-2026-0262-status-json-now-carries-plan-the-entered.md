---
class: added
trace: FEAT-LOOP-2026-0262
---
STATUS.json now carries `plan`: the entered gate number and every gate of the plan, in order, with its status and each unit's id, status and type as they are on disk. It is recomputed at run start, after each unit outcome and after each gate status write; heartbeat writes repeat the last value. Report only: no gate, arm, close or merge verdict reads it. Documented in `docs/status-file.md`.
