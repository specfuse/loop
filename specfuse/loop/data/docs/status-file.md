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
| `activity` | string | What the run is doing: `attempt`, `broad_run`, `close_suite`, `judge`, `close`, `batch_wait` or `between`. `close_suite` is the once-per-tree `tier: close` suite that runs before a terminal close. `close` is an attempt of a `close` or `close-intermediate` unit; `phase` keeps its own values. | Every write |
| `gate` | string or null | Name of the gate command running, when one does. | Every write |
| `gates_running` | array of strings | Names of the gate commands running, in start order. | Every write |
| `started_at` | string | ISO 8601 UTC time the current unit (or the run, between units) started. | Every write |
| `updated_at` | string | ISO 8601 UTC time of this write. | Every write |
| `elapsed_seconds` | number | Seconds since `started_at`. | Every write |
| `files_touched` | array of strings | Files the running attempt has changed so far; refreshed only while an attempt runs. | Every write |
| `stop_reason` | string or null | Why the run stopped; null while it runs. `waiting` when the run ended at return code 4. | Stop write |
| `batch_sessions` | array of objects | Batched sessions running ahead (`wu_id`, `started_at`). Absent when none runs. | While batched sessions run |
| `plan` | object | What is left: `{gate, gates: [{gate, status, units: [{id, status, type}]}]}`; a unit with status `waiting` also carries `waits_on` and `resume_at` (see "Waiting units" below). `gate` is the gate number this run entered; `gates` lists every gate of the plan, in order, with its status and its units' statuses and types as they are on disk. Recomputed at the start of the run, after each unit outcome and after each gate status write; a heartbeat write repeats the last value. | Every write after the run starts |
| `halt_at` | object | Where this run stops: `{gate, kind, unit, units_left, arms_next, needs_person, reason}`. See below. Recomputed with `plan`. | Every write after the run starts |
| `eta` | object or null | Estimated time to `halt_at`: `{mid_seconds, lo_seconds, hi_seconds, to, basis, samples}`. See below. Recomputed with `halt_at`; `mid_seconds` is re-derived on every write. | Every write after the run starts |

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
  gate is done), `waiting` (every unit left only waits on a time or a check: see "Waiting
  units"), `done` (the terminal gate ends, or every gate has passed).
- `unit`: the unit the run stops before, for `human`, `budget`, `blocked` and `waiting` (the
  first waiting unit); otherwise null.
- `units_left`: units still to finish before the stop, including any running now.
- `arms_next`: for `gate_end` only. `false` when `autonomy_default` is not `auto`; under
  `auto`, whether the arm predicate would arm the next gate, or null when that gate's drafts do
  not exist yet (plan-next writes them at the gate end). Null for every other kind.
- `needs_person`: true for `arm`, `human`, `budget`, `blocked`, and for `gate_end` with
  `arms_next` false; false for `waiting`, for `done` and for `gate_end` with `arms_next` true;
  null when `arms_next` is null.
- `reason`: one line in words for `kind`.

## Waiting units

A unit whose front matter has `waits:` (a `not_before` time and/or a named `check`) is parked by
the driver as `waiting` when its dependencies are done and its wait is not over. It is not a
person's problem: no human step is needed, and a later run resumes it by itself once the wait is
over.

- `plan` units with status `waiting` carry two more keys. `waits_on` is an object with only the
  keys the unit's `waits:` has: `not_before` (ISO 8601 with an offset) and `check` (the name of
  the `wait_checks:` entry in `.specfuse/verification.yml`). `resume_at` is the ISO 8601 time the
  driver will next look at the wait: the `not_before` when it is ahead, else the last check's time
  plus `every`, else now (a check is due). Units in any other status carry neither key.
- `halt_at.kind` is `waiting` when nothing can run but waiting units (and the units behind them);
  `halt_at.needs_person` is false and `halt_at.unit` is the first waiting unit.
- A run that stops only for that reason sleeps while the next `resume_at` is within `--wait-limit`
  (default `60m`; `0` never sleeps), and otherwise exits with **return code `4`**. Its
  `stop_reason` is `waiting`. Return code 4 is distinct from 1 (a person is needed), 2 (unarmed
  drafts) and 3 (driver restart); nobody needs to act, and running the feature again resumes the
  waiting units once their time has come.
- A wait older than the unit's `give_up_after` (default `7d`, counted from `waiting_since`) is
  given up: the unit becomes `blocked_human`, the run halts for a person (return code 1) and the
  usual `blocked` reporting applies.
- `eta` is `null` while `halt_at.kind` is `waiting`. Herdr shows a run stopped for `waiting` as
  `idle`, not `blocked`.

## `eta`

`eta` is an **estimate**, not a promise, of the time until the run reaches `halt_at`. The loop
reports it; nothing reads it back. The range `[lo_seconds, hi_seconds]` is the middle half of
what this repository's own history gave: in a backtest over its events the actual time fell
inside it half the time, below it a quarter of the time and above it a quarter.

- `mid_seconds`: `max(units_left * mean - since, 0.2 * mean)`. `mean` is the mean interval
  between consecutive `task_completed` events of this feature, where an interval of 3 hours or
  more is a pause and is dropped. `since` is the time from the later of the run's start and the
  feature's last completion to now, while the run is live (zero once it has stopped).
- `lo_seconds`, `hi_seconds`: `mid_seconds` times `ETA_LOW` and `ETA_HIGH` (`specfuse/loop/eta.py`),
  the 25th and 75th percentiles of actual / estimate measured by `scripts/eta_backtest.py`.
- `to`: `"done"` when `halt_at.kind` is `done` or the halt is the last gate's end; otherwise
  `"gate <halt_at.gate>"`.
- `basis`: `feature` when this feature has four or more intervals; otherwise `repo`: the most
  recent 40 intervals of each of the repo's eight most recently active other features are added.
- `samples`: the number of intervals the mean is taken over.

`eta` is `null` when fewer than three intervals exist, when `halt_at.units_left` is 0, and when
`halt_at.kind` is `arm`, `human`, `budget`, `blocked` or `waiting`: the stop then waits on a
person, or on a time or a check that has no duration to estimate (a waiting unit says when the
driver will look again in its own `resume_at`). `specfuse-loop --watch` shows it as
`~42m (28m–60m) to gate 2`.

## `--watch --json`

`specfuse-loop --watch --json` follows the file for a reader with no terminal (a script, an agent's
shell tool, a CI step). It reads the file only, takes no lock and writes nothing. `--json` without
`--watch` exits 2.

Each stdout line is one compact UTF-8 JSON object, newline-terminated, with no ANSI codes:

```json
{"status": {"...": "STATUS.json as read"}, "stale": false, "age_seconds": 3.2}
```

- `status`: the file's object, unchanged. No key is added to it.
- `stale`: `true` when the file has not been rewritten for more than three heartbeat intervals.
- `age_seconds`: seconds since `updated_at`, or `null` when it cannot be read.

A line is printed for the first readable status, then whenever `wu_id`, `attempt`, `phase`,
`activity`, `gate`, `gates_running`, `stop_reason`, `halt_at` or `plan` changes, and when the file
goes stale or stops being stale. `updated_at`, `elapsed_seconds` and `eta` move on every beat and
print nothing on their own. It never redraws, on a terminal or off one.

Exit codes: 0 after the line whose `phase` is `stopped`; 1 when there is no status file (the message
is on stderr, stdout is empty); 2 for `--json` without `--watch`; 130 on Ctrl-C.

## Events as they happen

A coordinator that should hear about a run while it runs, instead of polling this file, sets
`escalation.event_command` in `.specfuse/agent-policy.yml`:

```yaml
escalation:
  event_command: "notify-coordinator --source specfuse"
```

The command is split into an argument list and never run through a shell (no pipes, `;` or
`$VAR` expansion; for anything that needs them, name a script). The event's name is appended
as its last argument. It runs on:

| Event | When |
| --- | --- |
| `unit_started` | Attempt 1 of a unit begins. |
| `retry` | Attempt 2 or later of a unit begins. |
| `unit_completed` | A unit's outcome is `done`. |
| `unit_blocked` | A unit stops for a person: its status is written `blocked_human`, or a `human_escalation` names it. Sent once per attempt. |
| `gate_reached` | The gate's status is written at its end (after `plan` and `halt_at` follow it). |
| `stop` | The run ends. |
| `unit_waiting` | The driver parks a unit `waiting`: its `waits:` is not yet satisfied. Sent once per park. |
| `wait_check_ran` | A named wait check ran for a waiting unit. |
| `unit_wait_satisfied` | A waiting unit's wait is over (its time has come or its check exited 0): it is dispatched in the same run. |

Its environment carries (an absent value is the empty string):

| Variable | Value |
| --- | --- |
| `SPECFUSE_EVENT` | The event, as above. |
| `SPECFUSE_FEATURE` | Feature ID. |
| `SPECFUSE_RUN_ID` | This file's `run_id`. |
| `SPECFUSE_WORK_UNIT` | The unit the event is about; empty for `gate_reached`. |
| `SPECFUSE_ATTEMPT` | The unit's current attempt. |
| `SPECFUSE_GATE` | The gate the unit belongs to, or the gate reached. |
| `SPECFUSE_STATUS_FILE` | Absolute path of this file, to read the whole status. |
| `SPECFUSE_HALT_GATE`, `SPECFUSE_HALT_KIND`, `SPECFUSE_UNITS_LEFT` | `halt_at`'s `gate`, `kind` and `units_left` at that moment. |
| `SPECFUSE_NEEDS_PERSON` | `halt_at.needs_person`: `true`, `false`, or empty for null. |
| `SPECFUSE_MESSAGE` | One plain line in words. |
| `SPECFUSE_STOP_REASON` | On `stop` only: `halted`, `awaiting_review`, `complete`, `waiting`, `error` or `stopped`, the same value as `stop_reason`. |

`SPECFUSE_HALT_*` is what the run **predicts**: it is copied from `halt_at`, never worked out
again. `SPECFUSE_STOP_REASON` is what **happened**, including the stops `halt_at` does not
predict (an escalation, a failing broad run, an error).

`unit_waiting`, `wait_check_ran` and `unit_wait_satisfied` are also appended by the driver to
the feature's `events.jsonl` (the driver's own log, registered in `driver-event.schema.json`),
each with the unit as `correlation_id`: `unit_waiting` carries `waits_on` and `resume_at`;
`wait_check_ran` carries `check`, `exit_code` (null on a timeout), `timed_out`,
`duration_seconds` and `output_tail`; `unit_wait_satisfied` carries `waits_on`. The hook only tells
a coordinator at the moment it happens.

Guarantees:

- **It never fails, slows or changes a run.** The driver only queues the event. One
  background worker runs one command at a time, with stdin, stdout and stderr closed, and
  kills it after 10 seconds. A failure, a missing program or a timeout is logged as a warning
  (the exception type or exit code only) and changes neither the exit code nor
  `events.jsonl`. Nothing is written to `events.jsonl` or to this file.
- **Bursts coalesce.** While a command runs, a queued event of the same type for the same
  unit is replaced by the newer one. `unit_blocked`, `gate_reached` and `stop` are never
  dropped; past 64 queued events the oldest other one is dropped and the count logged.
- **`stop` is delivered before the process exits**: the driver waits at most 11 seconds per
  event still queued, and never more than 20 seconds in all.

`escalation.notify_command` and the chat webhook keep their meaning: they run once, at the
stop only. A project that sets both `notify_command` and `event_command` gets the stop from
each.
