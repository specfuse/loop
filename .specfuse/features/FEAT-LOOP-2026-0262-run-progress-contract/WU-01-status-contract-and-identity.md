---
id: FEAT-LOOP-2026-0262/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - scripts/sync-scaffold-docs.txt
  - tests/test_status_contract.py
produces_driver_helper:
  - run_identity
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T17:44:54.625554+00:00
duration_seconds: 124.822
cost_usd: 0.418563
input_tokens: 28
output_tokens: 10861
---

# T01 — walking skeleton: the documented, versioned status file with identity

**Objective.** Make gate 1's `feature_oracle` runnable and turn Definition-of-done clauses 1,
2 and 5 green. This is the tracer bullet: wire the thinnest path from `loop.run()` to a
documented, versioned STATUS.json and the test that holds the two together.

**Context.** `FEAT-LOOP-2026-0262/T01`; decisions 3, 5 and 8 in `PLAN.md`.

- `progress.py` `_rewrite_status` builds the status dict; `_write_stop_reason` builds the
  stop write. Both gain `schema_version`, `pid`, `host`, `heartbeat_seconds`, `branch`,
  `repo_root` and `run_id`, computed once in `begin_run` (`run_id` from the run's start time
  and pid, decision 5) and kept on `_Run`. `branch` and `repo_root` come from `loop.py`, which
  already knows them when it calls `begin_run`: a `run_identity(...)` helper in `loop.py`
  gathers them and passes them in, rather than `progress.py` shelling out to `git`.
  `heartbeat_seconds` is the value `resolve_heartbeat_seconds` returns.
- A stop write for a run that never reached `begin_run` (`_write_stop_reason`'s fallback
  dict) carries the same identity fields where known and `null` otherwise; the doc says which.
- `docs/status-file.md`: one table of every key, with type, meaning, when written, and what a
  reader may rely on (including: `updated_at` older than 3 × `heartbeat_seconds` with `pid`
  gone means the driver is dead; `run_id` is opaque; unknown keys must be ignored). Add the
  file to `scripts/sync-scaffold-docs.txt` and run `scripts/sync-scaffold.sh` so the packaged
  copy exists.
- `tests/test_status_contract.py` with these classes: `TestDocumentedKeys` (clause 1, reading
  real STATUS.json writes from a stubbed run), `TestIdentity` (clause 2), `TestReportOnly`
  (clause 5: no verdict module imports `progress` or reads `STATUS.json` to decide),
  `TestRunWideHeartbeat` skipped naming T02, `TestEventDurations` skipped naming T03.
  `TestDocumentedKeys` collects keys from the writes it can reach today; T02 adds `activity`
  and must update the doc in the same unit.

**Acceptance criteria.**

1. `tests.test_status_contract.TestDocumentedKeys`, `TestIdentity` and `TestReportOnly` fail
   on HEAD (the module does not exist) and pass after.
2. `TestDocumentedKeys` includes a positive control: monkeypatching an extra key into the
   status dict makes the documented-keys check report it.
3. Two `loop.run()` calls in the same test produce different `run_id` values; every write of
   one run carries the same `run_id`.
4. `python3 -m unittest tests.test_run_progress tests.test_herdr tests.test_scaffold_data_in_sync -b`
   passes.
5. `python3 -c "from specfuse.loop.progress import write_status, status_path"` exits 0, and
   `test -f specfuse/loop/data/docs/status-file.md`.

**Do not touch.** The meaning of any existing STATUS.json key. The heartbeat thread's timing
and start/stop sites (T02). Event payloads (T03). `herdr.py`. Any verdict module.

**Verification.** The narrow tier for `implementation`, plus AC4's command.

**Escalation triggers.** If `branch` or `repo_root` cannot be passed from `loop.py` without
a new `git` call on the run's hot path, block and name the call site rather than adding the
call.
