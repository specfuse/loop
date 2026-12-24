---
id: FEAT-LOOP-2026-0262/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_status_contract.py
produces_driver_helper:
  - set_run_activity
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T17:46:59.828158+00:00
duration_seconds: 141.867
cost_usd: 0.408274
input_tokens: 34
output_tokens: 10346
---

# T02 — a heartbeat for the whole run, and the `activity` field

**Objective.** Turn Definition-of-done clause 3 green.

**Context.** `FEAT-LOOP-2026-0262/T02`; decision 6 in `PLAN.md`.

- Today the heartbeat thread starts at the attempt (`_progress.start_heartbeat`, `loop.py`
  ~14999) and stops after it (~15020), so a broad run (`gate_broad_run_check`, ~8007, called
  around ~14620), a judge (`run_judge_session`, ~12765), a close and a batch wait
  (`batch_session_started`, ~10060) leave STATUS.json unchanged for minutes.
- Run the heartbeat from `begin_run` to `end_run` instead, so it covers all of those. The
  per-attempt part (`files_touched` from `_paths_differing_from`) applies only while an
  attempt runs; between attempts the beat rewrites `updated_at`, `elapsed_seconds` and
  `activity` only.
- Add `activity` (`attempt | broad_run | judge | close | batch_wait | between`), set at those
  call sites through one `set_run_activity(...)` helper in `loop.py` that calls into
  `progress.py`, beside `phase`. `phase` keeps its values and meanings. `close` is an
  attempt of a `close` / `close-intermediate` unit.
- Update `docs/status-file.md` (and its packaged copy via `scripts/sync-scaffold.sh`) with
  `activity`, so T01's documented-keys test stays green.

**Acceptance criteria.**

1. `tests.test_status_contract.TestRunWideHeartbeat` fails on HEAD (remove its skip) and
   passes after. With `defaults.heartbeat_seconds: 1`, a stub broad gate, a stub judge
   session and a batch wait that each run for 3 s read STATUS.json while they run and see
   `updated_at` change at least twice and `activity` equal `broad_run`, `judge` and
   `batch_wait` respectively.
2. After `run()` returns, and after a run whose stubbed session raises, no thread started by
   `progress.py` is alive (`threading.enumerate()`).
3. `tests.test_status_contract.TestDocumentedKeys` passes with `activity` documented.
4. `python3 -m unittest tests.test_run_progress tests.test_herdr -b` passes; no existing
   assertion on `phase` is edited.

**Do not touch.** The values or meaning of `phase`. `dispatch()`. Event payloads (T03).
Any verdict module: the hooks report, they decide nothing.

**Verification.** The narrow tier for `implementation`, plus AC4's command.

**Escalation triggers.** If the run-wide thread's `git` calls contend with the driver's own
(index lock errors), block with the evidence rather than adding a lock around every driver
`git` call. If a call site above cannot be hooked without changing its return value or
control flow, block and name it.
