---
id: FEAT-LOOP-2026-0265/T02
type: implementation
status: done
planned_cost_usd: 2.50
model: sonnet
effort: high
produces:
  - specfuse/loop/oracle_reach.py
  - tests/test_oracle_reach_order.py
  - tests/test_oracle_reach_oracle.py
runs_tests:
  - tests/test_oracle_reach.py
  - tests/test_caller_check_ratchet.py
  - tests/test_judge_path_registry.py
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-30T01:12:58.378176+00:00
attempts: 1
duration_seconds: 129.133
cost_usd: 0.46526
input_tokens: 30
output_tokens: 15362
---

# T02 — landed sets follow the driver's dispatch order; every declared selection format maps

**Objective.** A needed file is reported red after exactly the units the driver would run before
any producer of it lands, and a produced test file is recognised in the oracle command in whatever
selection format the project's `verification.yml` declares.

**Context.** `FEAT-LOOP-2026-0265/T02`; `GATE-01.md` clause 2; PLAN.md decisions 6(b), 7, 14, 15. In
`oracle_reach.py` replace T01's plan-order walk with the wave simulation of decision 7: repeat
`stop_rules.ready_units(units, done)` over the gate's units as dicts (`id`, `status` with `draft`
mapped to `pending`, `depends_on`), take the frontier in plan order, add it to the order and to
`done`, until the frontier is empty; units already `done` start in `done`; `blocked_human` and
`abandoned` never enter it, nor do their dependents. Red-after subjects are the substantive units in
that order (`lint_plan.GATE_PROPORTIONALITY_SUBSTANTIVE_TYPES`). A unit that never runs is never
red-after; a file whose only producers never run is red after every substantive unit that runs.
Produces entries containing `*?[` match a named path by `fnmatch`. For mapping (b), use every
`code` gate's `loop.resolve_narrow_selection_config(gate)` from `cfg` (de-duplicated, the default
when `cfg` declares none) and `loop.render_selected_tests`; a gate whose config raises is skipped.
`class_name` items match the command at a word boundary; `path` items as a token, as in (a).

**Acceptance criteria.**

1. Red first: `tests/test_oracle_reach_order.py::DispatchOrderTest::test_file_the_second_root_produces_is_red_after_the_first_root`
   (new) fails on HEAD.
2. `DispatchOrderTest` (clause 2): two roots A, B (plan order A, B) — a file B produces is red after
   A only, a file A produces is not reported; a root listed after a chain's second unit runs in the
   first wave; `done`, `blocked_human` and `abandoned` units behave as above; `human` and `close`
   units are never red-after. `SelectionFormatTest`: a glob producer, `class_name`
   (`src/test/java/FooTest.java` ↔ `-Dtest=FooTest`, not `-Dtest=FooTestX`) and `path` formats from a
   fixture `verification.yml`.
3. `tests/test_oracle_reach_oracle.py` gains `TwoFirstUnitsEndToEndTest`: through the CLI, the
   two-roots fixture prints one line red after A and naming B as producer; the module's T01 class
   still passes.
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `specfuse/loop/stop_rules.py` (called, not edited); `specfuse/loop/lint_plan.py`
(T01 wired it; T04 owns its next change); `specfuse/loop/loop.py`; source scanning (T03).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If matching the driver's order needs a change to `stop_rules.ready_units`,
stop and block: the check must read the driver's frontier, not a copy. If a fixture shows the
driver's real dispatch walk (`loop.run`, the `pending = ready(units, done_ids)` loop) disagreeing
with decision 7, block with the case.
