---
id: FEAT-LOOP-2026-0262/T03
type: implementation
status: blocked_human
attempts: 2
planned_cost_usd: 2.50
produces:
  - specfuse/loop/loop.py
  - tests/test_status_contract.py
produces_driver_helper:
  - unit_wall_seconds
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T17:49:21.994112+00:00
escalation_reason: deterministic_refusal_repeat
duration_seconds: 30.602
cost_usd: 0.238667
input_tokens: 18
output_tokens: 2865
---

# T03 — durations on `task_completed`, `broad_run_result` and `judged`

**Objective.** Turn Definition-of-done clause 4 green.

**Context.** `FEAT-LOOP-2026-0262/T03`.

- `task_completed` is built at one site (`loop.py` ~15895); add `wall_seconds`, computed by a
  `unit_wall_seconds(...)` helper in `loop.py`: the time from the unit's first dispatch to now. The unit's front matter `started_at` is written at its
  first dispatch and survives retries and driver restarts; use it, not this run's clock.
- `broad_run_result` (~14630) and `judged` (~15764) gain `duration_seconds`, measured around
  the broad run and the judge session with `time.monotonic()`.
- Driver events have no per-type payload schema, so nothing under
  `specfuse/loop/data/schemas/` changes; the events still validate against
  `driver-event.schema.json` (LEARNINGS `[FEAT-LOOP-2026-0250/T01]`: pin the packaged schema
  and clear the validator caches in the test).

**Acceptance criteria.**

1. `tests.test_status_contract.TestEventDurations` fails on HEAD (remove its skip) and passes
   after: `task_completed` carries a non-negative `wall_seconds` for a unit that passed on its
   first attempt and for one that needed two, the second spanning two `loop.run()` calls;
   `broad_run_result` and `judged` carry a non-negative `duration_seconds` close to a stub's
   known sleep.
2. Every event in those runs validates through `validate_event` against the packaged schema.
3. `python3 -m unittest tests.test_run_progress tests.test_gate_timings tests.test_run_gate_result_wiring -b`
   passes.

**Do not touch.** Any existing payload field. `gate_result` (FEAT-LOOP-2026-0250). The
status file (T01, T02).

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If the unit's front matter `started_at` is rewritten on a retry (so
it is not the first dispatch), block and say so rather than computing `wall_seconds` from
another source.
