---
id: FEAT-LOOP-2026-0263/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/progress.py
  - specfuse/loop/progress_events.py
  - specfuse/loop/eta.py
  - specfuse/loop/herdr.py
  - specfuse/loop/loop.py
  - specfuse/loop/data/schemas/driver-event.schema.json
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_unit_waits_reporting.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T19:07:49.163306+00:00
duration_seconds: 403.033
cost_usd: 1.366114
input_tokens: 84
output_tokens: 33826
---

# T05 — STATUS.json, events and the status-file contract know `waiting`

**Objective.** A coordinator reading STATUS.json or the progress hook sees what a unit waits on and
when the driver will look again, and never sees a person as needed for a wait.

**Context.** `FEAT-LOOP-2026-0263/T05`; `GATE-01.md` clause 6; PLAN.md decision 8. STATUS.json is
written by `progress._rewrite_status` (`<feature>/work/STATUS.json`); `_plan_view` copies unit
statuses; `_halt_view` and `_HALT_REASONS` map stop kinds (a missing kind raises); `_stop_reason`
gives the run's outcome. `eta.NO_ETA_KINDS` and `herdr._STOP_STATES` list stop kinds and reasons
(unlisted reasons show as blocked in Herdr: a wait should show as waiting, or the closest
non-blocked state Herdr offers). Events: `build_event` call sites must be registered in
`specfuse/loop/data/schemas/driver-event.schema.json` (`tests/test_driver_event_registry_covers_emitters.py`);
the vendored `event.schema.json` is orchestrator-owned and not edited. Progress-hook events are
`progress_events.EVENTS`. Contract doc: `docs/status-file.md`, mirrored to
`specfuse/loop/data/docs/status-file.md` by `scripts/sync-scaffold.sh`. Adding keys does not bump
`SCHEMA_VERSION`.

**Acceptance criteria.**

1. Red first: `tests/test_unit_waits_reporting.py` (new) fails on HEAD.
2. After a run that parks a unit, STATUS.json shows that unit with `status: waiting`, `waits_on`
   (the `not_before` and/or check name) and `resume_at`; `halt_at.kind` is `waiting`; after a return
   code 4, `stop_reason` is `waiting`.
3. `unit_waiting`, `wait_check_ran` (exit code, duration, output tail) and `unit_wait_satisfied` are
   emitted at the matching moments, registered in `driver-event.schema.json`, and in
   `progress_events.EVENTS`.
4. `eta` and `herdr` accept the new kind and reason without error; Herdr does not report a waiting
   run as blocked.
5. `docs/status-file.md` and its packaged copy document the status, the fields, the kind, the stop
   reason, the events and return code 4, and are identical after the sync script.
6. `python3 -m unittest tests.test_unit_waits_reporting tests.test_unit_waits tests.test_run_progress
   tests.test_progress_events tests.test_driver_event_registry_covers_emitters -b` passes.

**Do not touch.** Deciders (T04) and lint (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 6.

**Escalation triggers.** A contract test that pins the status-file field list or the event list:
update it with the new entries and say so.
