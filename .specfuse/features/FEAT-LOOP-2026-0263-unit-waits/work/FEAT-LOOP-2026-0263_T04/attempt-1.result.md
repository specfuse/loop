```result
status: complete
summary: Every decider now treats a waiting unit as neither done nor a human block. `blocked_stop` no longer reports waiting units, and `next_stop` returns `waiting` (rc 4) when only waiting units block. `describe_stranded_units` names a waiting unit and its dependents as waiting. `gate_eval`, `arm_eval`, `lint_closing` and `Backend.set_wu` already behaved correctly, and the new tests prove it.
forward_note: In `stop_rules`, `blocked_stop` and `waiting_stop` now share `_stranded` and `_explained_by_waiting`. A unit is explained by waiting only if every unmet dependency is waiting or explained by waiting. A unit that also depends on a `blocked_human` or abandoned unit stays in `blocked_stop`. In `run()` the existing order still works. `blocked_stop` is None for a waiting-only gate, then `waiting_stop` ends with rc 4. T05 can read `Stop.kind == "waiting"` from `next_stop` for `halt_at`. `describe_stranded_units` has a new waiting branch, and `run()` does not reach it for a waiting-only gate.
files_changed:
  - specfuse/loop/stop_rules.py
  - specfuse/loop/loop.py
  - tests/test_unit_waits_deciders.py
acceptance_criteria:
  - text: "Red first: tests/test_unit_waits_deciders.py fails on HEAD, one test per site with a waiting unit"
    met: true
    evidence: "The first run against unmodified source gave 6 failures: three `blocked_stop`, `next_stop` returned 'blocked' not 'waiting', and two `describe_stranded_units` ('waiting' not in message; 'abandoned' appeared in the generic fallback). The other site tests passed on HEAD, so they prove existing behaviour: `set_wu`, `gate_eval`, `arm_eval` and `lint_closing` already treat waiting correctly, and those modules are not edited."
  - text: "blocked_stop does not report a waiting unit as stranded; next_stop returns kind waiting when only waiting units block, and still returns human, blocked or budget when one applies first"
    met: true
    evidence: "TestStopRulesWaiting: blocked_stop returns None for a waiting unit and for units behind it. It still reports a blocked_human unit beside a waiting one, with wu_ids ('T01',). `next_stop` returns waiting rc 4 with needs_person False. A human unit, a blocked_human unit and the budget brake each win over waiting."
  - text: "The stranded-unit explanation names a waiting dependency as waiting, not as unexplained"
    met: true
    evidence: "TestDescribeStrandedWaiting: the message names F/T02 as waiting and does not contain 'no blocked, interrupted or abandoned' or 'Check PLAN.md'."
  - text: "gate_eval does not disable auto-close and arm_eval does not arm while a unit waits; a gate with all units done but one waiting does not end; lint_closing treats a waiting closing unit as not finished"
    met: true
    evidence: "TestGateEvalWaiting: a waiting unit adds no blocked_human_in_chain reason. It is not counted as passed: `final_attempt_not_passed: T02` is reported, so the gate does not end. TestArmEvalWaiting: a waiting unit counts as remaining planned cost (`budget_projection` fires, `would_arm` False), and a waiting unit alone fires no class. TestLintClosingWaiting: a waiting closing unit is returned by `_find_in_progress_closing_wu`. `next_stop` is never `gate_end` while a unit waits."
  - text: "python3 -m unittest tests.test_unit_waits_deciders tests.test_unit_waits tests.test_stop_rules -b passes, and so do the gate_eval, arm_eval and lint_closing test modules"
    met: true
    evidence: "Ran those modules plus tests.test_stranded_halt_cause and tests.test_halt_decisions_pinned unsandboxed: 216 tests, OK. The first sandboxed run had 50 errors from `require_session_env_writable` PermissionError, which is the sandbox and not the code. `ruff check specfuse .specfuse/scripts tests scripts` passed. The `changelog_fragments`, `event_type_gate` and `roadmap_link_gate` checks passed. `specfuse run --show-narrow` printed `python3 -m unittest tests.test_unit_waits_deciders -v -b`, which is covered by the run above."
```
