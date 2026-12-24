```result
status: complete
summary: Added specfuse/loop/stop_rules.py with select_gate, gate_entry_stop, pre_dispatch_stop (+budget_exceeded), blocked_stop (+ready_units), gate_end_arms, terminal_gate and next_stop; loop.run() now calls each at its T04 site (P1-P8), loop.ready and _should_halt_for_budget delegate to it, and stop_rules is in TestReportOnly's VERDICT_MODULES scan.
forward_note: T06 should build halt_at from stop_rules.next_stop(gates, units_by_gate, plan_fm, done_ids=, arm_payload=, budget_usd=, spent_usd=), which returns a frozen Stop(kind, rc, gate, wu_ids, human_wu_ids, arms_next, needs_person, terminal, ...); units/gates may be WorkUnit/GateNode or front-matter dicts. arms_next is false at the terminal gate. One process-rule slip: the session ran `git diff --stat` once (read-only).
files_changed:
  - specfuse/loop/stop_rules.py
  - specfuse/loop/loop.py
  - tests/test_stop_rules.py
  - tests/test_status_contract.py
acceptance_criteria:
  - text: "`python3 -m unittest tests.test_halt_decisions_pinned -v -b` passes, and `tests/test_halt_decisions_pinned.py` is byte-identical to T04's version."
    met: true
    evidence: "Ran 18 tests ... OK (run outside the sandbox: the session-env preflight probe is blocked inside it). The file was never written or edited this session."
  - text: "Each site in the T04 table now calls its `stop_rules` function; a test in `tests/test_stop_rules.py` asserts this by AST scan of `loop.py` (each function name is called inside `run`), with a positive control on a snippet that does not call it."
    met: true
    evidence: "TestDriverCallsStopRules.test_run_calls_each_site_function (select_gate, gate_entry_stop, pre_dispatch_stop, blocked_stop, gate_end_arms, terminal_gate inside run) and test_positive_control_snippet_without_the_call; sites at loop.py P1 ~14463, P2 ~14639, P4 ~14775, P3 ~14864, P5 ~16698, P6/P7 ~16786, P8 ~16828."
  - text: "`tests/test_stop_rules.py` unit-tests each function on plain data, including `next_stop` on: gate awaiting review, drafts in the entered gate, a `human` unit, the budget brake, a `blocked_human` unit, each `autonomy_default`, and all gates passed."
    met: true
    evidence: "TestNextStop: test_gate_awaiting_review, test_drafts_in_entered_gate, test_human_unit, test_budget_brake, test_blocked_human_unit, test_autonomy_review/supervised/absent/auto_clean/auto_dirty, test_all_gates_passed, plus per-function classes; python3 -m unittest tests.test_stop_rules: 49 tests OK."
  - text: "`python3 -m unittest tests.test_status_contract tests.test_arm_wiring tests.test_human_work_unit tests.test_gate_budget_post_dispatch -b` passes, with `stop_rules` in `TestReportOnly`'s scan."
    met: true
    evidence: "Ran 41 tests ... OK (outside the sandbox); VERDICT_MODULES now includes \"stop_rules\", guarded by test_stop_rules.TestDriverCallsStopRules.test_report_only_scan_covers_the_module."
```
