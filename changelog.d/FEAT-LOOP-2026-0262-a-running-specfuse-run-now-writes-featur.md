---
class: added
trace: FEAT-LOOP-2026-0262
---
A running `specfuse run` now writes `<feature>/work/STATUS.json` as a documented, versioned contract: `docs/status-file.md` (also packaged with the scaffold) lists every key with its type, meaning and when it is written, and every write carries `schema_version: 1`. Each write, including the stop write, also identifies the run: `pid`, `host`, `heartbeat_seconds`, `branch` (null when detached), `repo_root` and an opaque `run_id`, fixed for the run and different for every run. Existing keys keep their names and meanings; the new keys are written first, so read the file as JSON and ignore keys you do not know. (#3836)
