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
