---
id: FEAT-LOOP-2026-0265/T01
type: implementation
status: done
planned_cost_usd: 3.00
model: sonnet
effort: high
produces:
  - specfuse/loop/oracle_reach.py
  - specfuse/loop/lint_plan.py
  - specfuse/loop/arm_eval.py
  - tests/test_oracle_reach.py
  - tests/test_oracle_reach_oracle.py
runs_tests:
  - tests/test_judge_path_registry.py
  - tests/test_caller_check_ratchet.py
  - tests/test_lint_produces_satisfiability.py
  - tests/test_lint_feature_oracle_declared.py
  - tests/test_gate_oracle_env_lint.py
  - tests/test_lint_plan_next_draft.py
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-30T01:10:09.206514+00:00
attempts: 1
duration_seconds: 168.875
cost_usd: 0.629195
input_tokens: 40
output_tokens: 17432
---

# T01 — walking skeleton: `specfuse lint` warns when the oracle names a later unit's module

**Objective.** Tracer bullet for the gate: wire the thinnest path so the oracle,
`tests/test_oracle_reach_oracle.py`, exists and passes. `specfuse lint` on the FEAT-LOOP-2026-0262
gate-2 shape prints one oracle-reach WARN naming the module, its producer, the units it is red after
and the fix. The full dispatch order and selection formats (T02), the Python source scan (T03) and
`--arming` with the auto-arm veto (T04) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0265/T01`; `GATE-01.md` clause 1; PLAN.md decisions 6(a)(b), 9, 13,
15, 16, 18, 24. New `specfuse/loop/oracle_reach.py`: a frozen `Finding` (gate label, path, how
reached, producers, red-after units, first unit, `definite: bool`); `oracle_reach_findings(feature_dir,
cfg=None, gates=None)` reading the graph (`plan_baseline.load_plan_graph`) and each WU's frontmatter
(`lint_plan.read_frontmatter`, imported inside the function: `lint_plan` will import this module);
`format_finding(f)` rendering decision 18's line. For now the order is the plan order of the gate's
units with `done` landed, and the mapping is (a) command tokens and (b) the default `python_module`
rendering (`loop.render_selected_tests` with `DEFAULT_NARROW_SELECTION_CONFIG`); a path counts only
when some unit in the gate produces it and it is absent under the repository root
(`feature_dir.parents[2]`). In `lint_plan._lint_impl`, next to `lint_gate_oracle_env`, call it with
`_verification_config(feature_dir)` and print `WARN: ` + each formatted finding; append nothing to
`errs`. Add `oracle_reach.py` to `arm_eval.JUDGE_MODULES` with its reason (decision 13)
(`[FEAT-LOOP-2026-0247/G1-CLOSE]`). Harness: `tests/test_gate_oracle_env_lint.py`'s fixture style;
the oracle runs the CLI in a subprocess (`sys.executable -m specfuse.loop.lint_plan`, `cwd` the
repository, the fixture under a temporary `<root>/.specfuse/features/`), importing only
`tests._loop_loader` and the standard library at module level.

**Acceptance criteria.**

1. Red first: `tests/test_oracle_reach_oracle.py::OracleReachEndToEndTest::test_oracle_naming_a_later_units_module_warns`
   (new) fails on HEAD.
2. `OracleReachEndToEndTest` (clause 1): the 0262 shape prints exactly one oracle-reach line naming
   `tests/test_status_plan_contract.py`, `tests.test_status_plan_contract`, the producer `/T06`, the
   red-after units `/T04` and `/T05`, "skipped skeleton" and `produces:`, with exit 0; the fixed
   shape prints none; the pytest path-form fixture is red after T01 and T02; a passed gate, a `done`
   feature, an existing needed file and a gate without an oracle print none.
   `tests/test_oracle_reach.py` covers the token split (`::`, `=`, quotes, `&&`) and the dotted
   segment-boundary match (`tests.test_x` does not match `tests.test_xy`).
3. `python3 -m specfuse.loop.lint_plan .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit`
   prints no oracle-reach line (this gate's own oracle is produced by this unit).
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `specfuse/loop/stop_rules.py` and `specfuse/loop/criteria_state.py` (read, not
edited; decisions 7, 22); `lint_plan.main` and `lint_plan_next_draft` (T04); `specfuse/loop/loop.py`.

**Verification.** The narrow tier for `implementation`;
`python3 -c "from specfuse.loop.oracle_reach import oracle_reach_findings, format_finding, Finding"`.

**Escalation triggers.** If an existing lint test fails because its fixture now prints an extra
WARN, the check fired on a fixture it should not: fix the check, never the test, and block if you
cannot tell which. If `oracle_reach_findings` is absent from the files you edited, emit
`status: blocked`.
