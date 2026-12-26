---
id: FEAT-LOOP-2026-0263/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/stop_rules.py
  - specfuse/loop/loop.py
  - tests/test_unit_waits_deciders.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T19:04:33.095073+00:00
duration_seconds: 195.688
cost_usd: 0.670427
input_tokens: 44
output_tokens: 18846
---

# T04 — every decider treats `waiting` as neither done nor a human block

**Objective.** No gate ends, arms, closes or reports a person as needed because a unit is waiting.

**Context.** `FEAT-LOOP-2026-0263/T04`; `GATE-01.md` clause 5; PLAN.md decision 7. Sites, from the
drafting recon: `stop_rules.blocked_stop` (a unit not done/abandoned is stranded today),
`stop_rules.next_stop` (predicts `halt_at`; add the `waiting` kind), `loop.describe_stranded_units`
(its "other" branch), `Backend.set_wu` (fires `unit_blocked` for blocked statuses only — keep it
so), the "remaining" lists in `loop.py`, `gate_eval.py` (auto-close is disabled by human escalations
read from events), `arm_eval.py` (`!= "done"` checks) and `lint_closing.py` (`_TERMINAL_WU_STATUSES`).
Some of these may already behave correctly for `waiting`: then the test proves it and the module is
not edited. The
`stop_rules.DISPATCHABLE` copy in `loop.py` is kept equal by `tests/test_stop_rules.py`.

**Acceptance criteria.**

1. Red first: `tests/test_unit_waits_deciders.py` (new) fails on HEAD, one test per site above with a
   `waiting` unit.
2. `blocked_stop` does not report a waiting unit as stranded; `next_stop` returns kind `waiting`
   when only waiting units block progress, and still returns `human`, `blocked` or `budget` when one
   of those applies first.
3. The stranded-unit explanation names a waiting dependency as waiting, not as unexplained.
4. `gate_eval` does not disable auto-close and `arm_eval` does not arm while a unit waits; a gate
   whose units are all done except one waiting unit does not end; `lint_closing` treats a waiting
   closing unit as not finished.
5. `python3 -m unittest tests.test_unit_waits_deciders tests.test_unit_waits tests.test_stop_rules
   -b` passes, and so do the `gate_eval`, `arm_eval` and `lint_closing` test modules.

**Do not touch.** Reporting (T05) and lint (T06) beyond what a decider test needs.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** A decider whose behaviour for `waiting` the PLAN does not settle: block and
name it.
