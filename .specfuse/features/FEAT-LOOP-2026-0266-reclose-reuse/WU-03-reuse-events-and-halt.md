---
id: FEAT-LOOP-2026-0266/T03
type: implementation
status: done
planned_cost_usd: 4.00
effort: high
produces_driver_helper:
  - format_close_suite_failure
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/progress.py
  - specfuse/loop/data/schemas/driver-event.schema.json
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_close_suite_events.py
  - tests/test_close_suite_oracle.py
runs_tests:
  - tests/test_gate_broad_run.py
  - tests/test_could_not_run.py
  - tests/test_status_contract.py
  - tests/test_driver_event_registry_covers_emitters.py
  - tests/test_scaffold_data_in_sync.py
  - tests/test_caller_check_ratchet.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:26:32.347271+00:00
attempts: 1
duration_seconds: 385.432
cost_usd: 0.654724
input_tokens: 54
output_tokens: 17480
---

# T03 — a reuse says what it reused, and a red close suite halts the gate

**Objective.** Every skip of the broad run or the close suite leaves an event naming the record and
the run it reuses, and a failing `tier: close` gate stops the gate before the close, as a red broad
run does.

**Context.** `FEAT-LOOP-2026-0266/T03`; `GATE-01.md` clauses 4 and 5; PLAN.md decisions 3, 18, 19,
24. In `pre_close_verification` (T01): on a skip, build `broad_run_reused` / `close_suite_reused`
with `gate`, `tree`, `gate_set`, `ran_at` and `reused_event`, found by scanning this feature's
`events.jsonl` for the latest `broad_run_result` / `close_suite_result` with the same gate, tree,
gate set and `ok: true` (`{event_type, timestamp}`, else `null`); flush and commit as bookkeeping.
On a red close suite follow the red broad-run branch: gate `awaiting_review`, `could_not_run` when
`detect_could_not_run` matched, else `human_escalation` with `reason: close_suite_gate_failure` and
the message from new `format_close_suite_failure(gate_number, failing, tree)`, rendered under
`escalation._PART_HEADINGS` as `format_human_unit_brief` does. Wrap the close-set run in
`set_run_activity("close_suite")`; add `close_suite` to `progress.ACTIVITIES` and to the
`activity` row of `docs/status-file.md`, copied byte for byte to `specfuse/loop/data/docs/`. Register
both reuse types in `driver-event.schema.json`.

**Acceptance criteria.**

1. Red first: `tests/test_close_suite_events.py::ReuseEventTest::test_close_suite_reuse_names_the_result_it_reuses`
   (new) fails on HEAD.
2. `ReuseEventTest`: a second `pre_close_verification` at the same key emits one
   `close_suite_reused` and one `broad_run_reused`, each with `reused_event.timestamp` equal to the
   first call's result event, and no result event. `RedCloseSuiteTest`: a failing close gate
   returns a non-zero exit, leaves the gate `awaiting_review` and the close undispatched and
   un-auto-closed, charges no unit, emits `close_suite_gate_failure`, and the message contains all
   six `escalation._PART_HEADINGS`; the next call after the gate is fixed re-runs it.
3. `tests/test_close_suite_oracle.py::ReCloseTest` asserts the `close_suite_reused` event on its
   `.specfuse/`-only case; the module's earlier classes still pass.
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** The reuse key and `changelog_fragments.py` (T02); `prepare_unit_dispatch` and
`judge.py` (T04); `order_gate_set` and `PROMPT_PREAMBLE` (T05); rules and skills (T06).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If `test_status_contract` pins the activity list and fails, extend the pin
with `close_suite`, keeping every existing value, and declare it in `produces_amended:`. If the red branch cannot know
whether the close would have auto-closed, block naming the missing input.
