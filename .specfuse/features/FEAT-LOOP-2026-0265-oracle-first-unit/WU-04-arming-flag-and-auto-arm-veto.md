---
id: FEAT-LOOP-2026-0265/T04
type: implementation
status: done
planned_cost_usd: 2.50
model: sonnet
effort: high
produces:
  - specfuse/loop/lint_plan.py
  - tests/test_oracle_reach_arming.py
  - tests/test_oracle_reach_oracle.py
runs_tests:
  - tests/test_oracle_reach.py
  - tests/test_oracle_reach_order.py
  - tests/test_oracle_reach_source_scan.py
  - tests/test_lint_plan_next_draft.py
  - tests/test_arm_eval_lint_class.py
  - tests/test_arm_eval.py
  - tests/test_rearm_close_gate.py
  - tests/test_caller_check_ratchet.py
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-30T01:17:51.427258+00:00
attempts: 1
duration_seconds: 148.201
cost_usd: 0.460133
input_tokens: 32
output_tokens: 12272
---

# T04 — `specfuse lint --arming` refuses, and an `auto` arm is withheld, on a definite finding

**Objective.** An operator who wants the check to refuse runs `specfuse lint --arming` and gets
exit 1 on a definite finding; under `auto`, a `plan-next` draft with a definite finding is not armed
by the driver but left for `/arm-gate`.

**Context.** `FEAT-LOOP-2026-0265/T04`; `GATE-01.md` clause 4 and its flag-scope table; PLAN.md
decisions 10–12, 19. In `lint_plan.py`: `lint(feature_dir, *, arming: bool = False)` passes the
keyword to `_lint_impl`; there, with `arming`, each definite finding is appended to `errs` as
`ERROR: ` + its formatted line instead of printed as WARN; probable findings stay WARN either way.
`main()` gains `--arming` (help text names the oracle-reach check and that other checks are
unchanged) and the usage string lists it; `--closing` still skips the structural lint.
`lint_plan_next_draft(feature_dir, just_closed_gate)` appends the formatted definite findings for
gate `just_closed_gate + 1` only (`oracle_reach_findings(..., gates=...)`) to the list it returns;
`arm_eval` is unchanged and its `plan_next_lint` class does the veto. Existing callers of `lint()`
(`rearm.py`, `ids.py`) and of `_lint_impl` (`loop.evaluate_fix_unit_insertion`) pass no keyword.

**Acceptance criteria.**

1. Red first: `tests/test_oracle_reach_arming.py::ArmingFlagTest::test_arming_flag_turns_a_definite_finding_into_an_error_and_exit_1`
   (new) fails on HEAD.
2. `ArmingFlagTest`: through the CLI on the 0262 fixture, `--arming` prints an `ERROR:` line and
   exits 1, without it a WARN and exit 0; a probable-only fixture exits 0 under `--arming`; on a
   fixture with no finding, `lint(dir)` and `lint(dir, arming=True)` return equal lists.
   `AutoArmVetoTest`: a two-gate fixture whose gate-2 drafts carry a definite finding gives
   `lint_plan_next_draft(dir, 1)` that line and `evaluate_arm_predicate(dir, 1)` a fired
   `plan_next_lint` with `would_arm` False; the fixed drafts give neither; a finding on gate 1 alone
   does not appear for `lint_plan_next_draft(dir, 1)`.
3. `tests/test_oracle_reach_oracle.py` gains `ArmingEndToEndTest` (the `--arming` exit-code pair
   through the CLI); the module's earlier classes still pass.
4. Probe (`planning-discipline.md` §4): run `python3 -m specfuse.loop.lint_plan <folder>` for every
   folder under `.specfuse/features/` and report, in the unit's notes, the number of folders, the
   oracle-reach lines found and, for each, whether it is a real defect. Every finding outside this
   feature's own test fixtures is either a real defect named in the notes or a bug to fix here.
5. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `specfuse/loop/arm_eval.py` (its veto is reused; decision 11);
`specfuse/loop/rearm.py`, `specfuse/loop/ids.py`, `specfuse/loop/loop.py` (they keep the default);
the findings' content and order (T01–T03); docs and skills (T05).

**Verification.** The narrow tier for `implementation`;
`python3 -m specfuse.loop.lint_plan --help` lists `--arming`.

**Escalation triggers.** If the criterion-4 probe finds a definite finding on a correct plan, the
escalation predicate is not zero: block with the folder and the line rather than narrowing the
check to pass. If an existing `arm_eval` or `lint_plan_next_draft` test fails, block: its fixtures
must stay clean.
