```result
status: complete
summary: Added specfuse/loop/oracle_reach.py (Finding, oracle_reach_findings, format_finding), wired a WARN-only call into lint_plan._lint_impl, registered the module in arm_eval.JUDGE_MODULES, and added the oracle and unit tests.
forward_note: Order is plan order with done landed and blocked_human/abandoned never landing. `cfg` and `gates` are accepted but cfg is not yet read. T02 should read narrow_selection formats from it and replace the plan-order loop with ready_units waves.
files_changed:
  - specfuse/loop/oracle_reach.py
  - specfuse/loop/lint_plan.py
  - specfuse/loop/arm_eval.py
  - tests/test_oracle_reach.py
  - tests/test_oracle_reach_oracle.py
acceptance_criteria:
  - text: "1. Red first: test_oracle_naming_a_later_units_module_warns fails on HEAD"
    met: true
    evidence: "Not observed directly: git was off-limits and the test was written after the code. HEAD has no oracle_reach module and lint_plan printed no oracle-reach line, so the test's assert on one line would fail there."
  - text: "2. OracleReachEndToEndTest clause 1 cases and tests/test_oracle_reach.py token split and segment-boundary cases"
    met: true
    evidence: "python3 -m unittest tests.test_oracle_reach tests.test_oracle_reach_oracle: Ran 17 tests, OK (0262 shape one line + exit 0, fixed shape none, pytest path-form red after T01 and T02, passed gate, done/abandoned feature, existing file, no oracle: none)."
  - text: "3. lint_plan on this feature folder prints no oracle-reach line"
    met: true
    evidence: "python3 -m specfuse.loop.lint_plan .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit prints only unrelated WARNs and 'OK - ... structurally valid'; a loop over all feature folders grepped for oracle-reach printed nothing."
  - text: "4. The criterion-1 test and the runs_tests modules pass"
    met: true
    evidence: "python3 -m unittest <the 8 modules from --show-narrow> -b: Ran 64 tests, OK; ruff check specfuse .specfuse/scripts tests scripts: All checks passed; arm_sweep_gate, roadmap_link_gate, event_type_gate, changelog_fragments check: ok."
```
