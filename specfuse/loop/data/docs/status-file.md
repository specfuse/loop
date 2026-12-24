# The run status file

`<feature folder>/work/STATUS.json` is rewritten atomically by a running `specfuse run`
(and once more when it stops). It is a report for coordinators (a dashboard, an
orchestrator, a chat bot): no gate, arm, close or merge verdict reads it.

Rules for a reader:

- Ignore keys you do not know. New keys are added without a `schema_version` bump;
  `schema_version` changes only when a key's meaning changes or a key is removed.
- `run_id` is opaque: compare it for equality, never parse it.
- The driver is dead when `updated_at` is older than 3 × `heartbeat_seconds` and `pid` is
  gone on `host`, and `phase` is not `stopped`.
- A stop write for a run that never reached `begin_run` (it failed before it started)
  carries `schema_version`, `pid` and `host`; `heartbeat_seconds`, `branch`, `repo_root`
  and `run_id` are `null` there, never an earlier run's values.

| Key | Type | Meaning | Written |
| --- | --- | --- | --- |
| `schema_version` | integer | Version of this contract. Currently `1`. | Every write |
| `pid` | integer | Process ID of the driver. | Every write |
| `host` | string | Host name the driver runs on. | Every write |
| `heartbeat_seconds` | integer or null | Interval at which the file is refreshed for the whole run, from start to stop (`defaults.heartbeat_seconds`, default 30). | Every write |
| `branch` | string or null | Git branch checked out when the run began; null when detached or unknown. | Every write |
| `repo_root` | string or null | Absolute path of the repository's working tree. | Every write |
| `run_id` | string or null | Opaque identifier, fixed for the whole run and different for every run. | Every write |
| `feature` | string | Feature ID being run. | Every write |
| `wu_id` | string or null | Unit being worked; null between units. | Every write |
| `attempt` | integer or null | Current attempt of `wu_id`. | Every write |
| `max_attempts` | integer or null | Attempt limit of `wu_id`. | Every write |
| `phase` | string | `agent`, `gate`, `between` or `stopped`. | Every write |
| `activity` | string | What the run is doing: `attempt`, `broad_run`, `judge`, `close`, `batch_wait` or `between`. `close` is an attempt of a `close` or `close-intermediate` unit; `phase` keeps its own values. | Every write |
| `gate` | string or null | Name of the gate command running, when one does. | Every write |
| `gates_running` | array of strings | Names of the gate commands running, in start order. | Every write |
| `started_at` | string | ISO 8601 UTC time the current unit (or the run, between units) started. | Every write |
| `updated_at` | string | ISO 8601 UTC time of this write. | Every write |
| `elapsed_seconds` | number | Seconds since `started_at`. | Every write |
| `files_touched` | array of strings | Files the running attempt has changed so far; refreshed only while an attempt runs. | Every write |
| `stop_reason` | string or null | Why the run stopped; null while it runs. | Stop write |
| `batch_sessions` | array of objects | Batched sessions running ahead (`wu_id`, `started_at`). Absent when none runs. | While batched sessions run |
| `plan` | object | What is left: `{gate, gates: [{gate, status, units: [{id, status, type}]}]}`. `gate` is the gate number this run entered; `gates` lists every gate of the plan, in order, with its status and its units' statuses and types as they are on disk. Recomputed at the start of the run, after each unit outcome and after each gate status write; a heartbeat write repeats the last value. | Every write after the run starts |
| `halt_at` | object | Where this run stops: `{gate, kind, unit, units_left, arms_next, needs_person, reason}`. See below. Recomputed with `plan`. | Every write after the run starts |

## `halt_at`

`halt_at` is the stop reached **if every remaining unit passes**. It is the answer of the
same functions the driver decides with (`specfuse/loop/stop_rules.py`), asked about the tree
as it is now; the report does not decide anything. An attempt that escalates its unit, a
failing broad run, the driver-restart halt and the terminal judge-editing stop are not
predicted.

- `gate`: number of the gate the run stops in; null when every gate has passed.
- `kind`: `arm` (the entered gate still has `draft` units: nothing is dispatched), `human`
  (a `human` unit is reached), `budget` (the gate's cost budget is reached), `blocked` (a unit
  can never finish: it is `blocked_human`, or depends on one), `gate_end` (every unit of the
  gate is done), `done` (the terminal gate ends, or every gate has passed).
- `unit`: the unit the run stops before, for `human`, `budget` and `blocked`; otherwise null.
- `units_left`: units this run still dispatches before the stop.
- `arms_next`: for `gate_end` only. `false` when `autonomy_default` is not `auto`; under
  `auto`, whether the arm predicate would arm the next gate, or null when that gate's drafts do
  not exist yet (plan-next writes them at the gate end). Null for every other kind.
- `needs_person`: true for `arm`, `human`, `budget`, `blocked`, and for `gate_end` with
  `arms_next` false; false for `done` and for `gate_end` with `arms_next` true; null when
  `arms_next` is null.
- `reason`: one line in words for `kind`.
