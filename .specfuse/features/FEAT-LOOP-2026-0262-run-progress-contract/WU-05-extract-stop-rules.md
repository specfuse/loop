---
id: FEAT-LOOP-2026-0262/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
produces:
  - specfuse/loop/stop_rules.py
  - specfuse/loop/loop.py
  - tests/test_stop_rules.py
  - tests/test_status_contract.py
produces_driver_helper:
  - select_gate
  - gate_entry_stop
  - pre_dispatch_stop
  - blocked_stop
  - gate_end_arms
  - terminal_gate
  - next_stop
model: opus
effort: high
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T21:20:40.624963+00:00
duration_seconds: 676.914
cost_usd: 2.181132
input_tokens: 70
output_tokens: 36289
---

# T05 — extract the pinned stop and arm decisions into `stop_rules.py`

**Objective.** Move each decision T04 pinned into one function in a new module,
`specfuse/loop/stop_rules.py`, and make the driver call that function at the site where it
decides today. Behaviour does not change: T04's tests pass unedited. T06's status writer will
call the same functions, so the report and the driver cannot drift (PLAN decision 2).

**Context.** `FEAT-LOOP-2026-0262/T05`; PLAN decisions 2 and 3; `GATE-02.md` clause 2.
`loop.py` and `tests/test_status_contract.py` exist (gate 1); this unit edits them.

- One function per pin, named as below. Signatures are yours; each takes plain data (the
  plan graph from `load_graph`, front matter dicts, the done set, the arm predicate's payload)
  and returns a decision, so a caller that is not mid-run can ask it.

  | pin | function |
  | --- | --- |
  | P1 | `select_gate(gates)` |
  | P2 | `gate_entry_stop(units)` |
  | P3, P4 | `pre_dispatch_stop(wu, ...)` (human unit; budget brake: move or wrap `_should_halt_for_budget`) |
  | P5 | `blocked_stop(units, done_ids)` |
  | P6, P7 | `gate_end_arms(plan_fm, arm_payload)` |
  | P8 | `terminal_gate(gate, gates)` |
  | — | `next_stop(...)`: composes the functions above into "where does a run entered now stop if every unit passes"; calls nothing else that decides |

- The arm predicate itself stays in `arm_eval.evaluate_arm_predicate`; `gate_end_arms` reads
  its payload, it does not re-implement it.
- `stop_rules.py` is a decision module: it must not import `progress` or read `STATUS.json`.
  Add it to `VERDICT_MODULES` in `tests/test_status_contract.py` so `TestReportOnly` scans it.
- The stops a run cannot foresee (an attempt escalating to `blocked_human`, a broad-run
  failure, the driver-restart halt, the terminal judge-editing stop) stay where they are;
  `next_stop` does not predict them. The module docstring says so.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_halt_decisions_pinned -v -b` passes, and
   `tests/test_halt_decisions_pinned.py` is byte-identical to T04's version.
2. Each site in the T04 table now calls its `stop_rules` function; a test in
   `tests/test_stop_rules.py` asserts this by AST scan of `loop.py` (each function name is
   called inside `run`), with a positive control on a snippet that does not call it.
3. `tests/test_stop_rules.py` unit-tests each function on plain data, including `next_stop`
   on: gate awaiting review, drafts in the entered gate, a `human` unit, the budget brake, a
   `blocked_human` unit, each `autonomy_default`, and all gates passed.
4. `python3 -m unittest tests.test_status_contract tests.test_arm_wiring tests.test_human_work_unit tests.test_gate_budget_post_dispatch -b`
   passes, with `stop_rules` in `TestReportOnly`'s scan.

**Do not touch.** `tests/test_halt_decisions_pinned.py`. `specfuse/loop/arm_eval.py` and
`specfuse/loop/gate_eval.py`. `specfuse/loop/progress.py` (T06). Any event payload.

**Verification.** The narrow tier for `implementation`, plus AC1's and AC4's commands.

**Escalation triggers.** **A pinned decision changed:** if any T04 test fails after the
extraction, stop. Do not edit the test, and do not adjust the code until the test passes by a
route that changes another decision. Report the block as a fenced `result` block
(`status: blocked`) naming the pin, the test, and the diff that broke it. Also block, the same
way, if a decision cannot be moved into a function without changing a return code, an event,
or the order of writes at its site; name the site.
