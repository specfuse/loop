---
id: FEAT-LOOP-2026-0266/T01
type: implementation
status: done
planned_cost_usd: 5.00
effort: high
produces_driver_helper:
  - run_gate_close_set
  - read_gate_close_suite
  - write_gate_close_suite
  - gate_close_suite_check
  - pre_close_verification
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/data/schemas/driver-event.schema.json
  - tests/test_close_suite_oracle.py
runs_tests:
  - tests/test_gate_broad_run.py
  - tests/test_tiered_verification_e2e.py
  - tests/test_gate_timings.py
  - tests/test_run_gate_result_wiring.py
  - tests/test_driver_event_registry_covers_emitters.py
  - tests/test_caller_check_ratchet.py
  - tests/test_judge_path_registry.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:17:36.163650+00:00
attempts: 1
duration_seconds: 337.517
cost_usd: 0.792029
input_tokens: 58
output_tokens: 20521
---

# T01 — walking skeleton: a `tier: close` gate runs once, before the terminal close

**Objective.** Tracer bullet for the gate: wire the thinnest path so the oracle,
`tests/test_close_suite_oracle.py`, exists and passes. A `tier: close` gate runs only in the close
set, once before the terminal `close`, and is recorded in `close_suite:`. The changelog key and the
gate-set digest (T02), reuse events, the red halt and the activity (T03), the prompt and judge
(T04), tier validation (T05) and docs (T06) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0266/T01`; `GATE-01.md` clauses 1 (resolution only) and 2; PLAN.md
decisions 1, 7, 9, 10, 16, 17, 20. In `specfuse/loop/loop.py`: `resolve_gate_tiers` gains `"close"`
and drops `tier: close` from `"narrow"` and `"broad"`; `probe_baseline` drops them; add
`GATE_TIERS`. Add `run_gate_close_set` (filter to the close tier, then `order_gate_set`, then
`_run_gate_set`; `_PHASE_GATE_RESULTS["close"]`), `read_gate_close_suite`, `write_gate_close_suite`
and `gate_close_suite_check`, modelled line for line on the broad-run trio (~line 8700), keyed by
`_current_tree_hash` for now. Lift the seat in `run()` (~line 16426: criteria repair, broad run)
into `pre_close_verification(...)`, called at the same place; for `wu.type == "close"` with a
non-empty close set it then runs `gate_close_suite_check` and emits `close_suite_result` on a real
run. Register `close_suite_result` in `driver-event.schema.json` (`event_types` and `$comment`).
Harness: `tests/test_gate_broad_run.py` (`scaffold_feature`, `_fake_dispatch`, judge stub).

**Acceptance criteria.**

1. Red first: `tests/test_close_suite_oracle.py::CloseSuiteEndToEndTest::test_first_terminal_close_runs_close_suite_once`
   (new) fails on HEAD.
2. `CloseSuiteEndToEndTest`: `loop.run` on a fixture whose `code` set has `tests` and a
   `tier: close` counter gate leaves the counter at 1, one `close_suite_result` with `ok: true`,
   and a `close_suite:` block; a fixture with no `tier: close` gate gets no block and no such event.
   `ReCloseTest` calls `pre_close_verification` twice for the close: across a `.specfuse/`-only
   commit the counter stays put; across a commit adding `src/x.py` it goes up by one.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `changelog_fragments.py` and the reuse key (T02); `format_broad_run_failure` and
the halt path (T03); `prepare_unit_dispatch`, `judge.py` (T04); `order_gate_set`'s validation and
`PROMPT_PREAMBLE` (T05); docs, rules, skills (T06).

**Verification.** The narrow tier for `implementation`;
`python3 -c "from specfuse.loop.loop import gate_close_suite_check, pre_close_verification"`.

**Escalation triggers.** If an existing broad-run test fails after the seat moves, the move changed
behaviour: fix the move, never the test. If `gate_close_suite_check` or `pre_close_verification` is
absent from the files you edited, emit `status: blocked`.
