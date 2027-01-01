<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0265, `specfuse lint` names every oracle file a unit would face before it exists

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Every clause of `GATE-01.md` has a test class that asserts it,
the gate's `feature_oracle` and the six oracle-reach modules pass in this session, no `unittest.skip`
survives in `tests/test_oracle_reach*.py`, and nothing I read or ran showed the code contradicting a
clause. Three rows of the flag-scope table, and half of one clause-4 sentence, are asserted by no test
(see the table below); under `GATE-01.md` ("How a mutation probe counts") those are proof gaps with
correct code, recorded in `FOLLOW-UPS.md`, and they do not make the verdict `not_met`. This close ran no
mutation probes (its acceptance criteria do not ask for them), so the proof-gap list is what reading the
tests found, not a survey.

## Measurements

Run in this session, fresh, unless a line says otherwise. No source or test file was edited; this
session wrote only this folder's `RETROSPECTIVE.md`, `FOLLOW-UPS.md`, `LEARNINGS-pending.md`, the close
unit's `verdict:` and one `changelog.d/` fragment.

carried forward: 0 criteria, re-measured: 20

`GATE-01-CRITERIA.md` carries twenty criteria (T01#1 to T05#3), all `unverified` when the close began and
none carried from an earlier attempt. The "red first" criteria ask that a test fail on the old tree; this
session did not run the old tree, so those stay `unverified`. The rest are covered by the runs below.

### feature_oracle: PASS

`python3 -m unittest tests.test_oracle_reach_oracle -v -b`: exit 0, `Ran 12 tests`, `OK`, no skips
(`OracleReachEndToEndTest` 7, `ArmingEndToEndTest` 3, `TwoFirstUnitsEndToEndTest` 1,
`ConsumerShapeEndToEndTest` 1).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_oracle_reach tests.test_oracle_reach_order tests.test_oracle_reach_source_scan tests.test_oracle_reach_arming tests.test_oracle_reach_docs tests.test_oracle_reach_oracle -b` | exit 0, `Ran 67 tests`, `OK` |
| `grep -n "skip" tests/test_oracle_reach*.py` | no `unittest.skip`, `skipIf`, `skipUnless`, `skipTest` or `expectedFailure` as a decorator or call in a test. Matches are the word "skipped" in assertions on the documentation text (`test_oracle_reach_docs.py:35,44`, `test_oracle_reach_oracle.py:125`, `test_oracle_reach.py:61`), two test names (`test_a_gate_whose_config_raises_is_skipped`, `test_syntax_error_file_is_skipped_and_the_rest_reported`, `test_undecodable_file_is_skipped`), and `@unittest.skip("T02 fills it")` at `test_oracle_reach_source_scan.py:105`, which sits inside a fixture string the test writes to disk as the oracle file being scanned, not on a test in the module |
| `git diff 061fd05d..HEAD --stat -- specfuse/ tests/` | 13 files; `loop.py`, `rearm.py` and `ids.py` are not among them |
| the driver's broad run, reused at this tree | `ok: true`, `failing: []`, ran 2026-12-30T01:59:56Z, 1007.5 seconds, 18 gates (`broad_run_reused` in `events.jsonl`, 2027-01-01T14:52:17Z). Not re-run in this session |
| `python3 -m specfuse.loop.changelog_fragments check` after the entry below | exit 0 |

### T04's probe, re-run

`for d in .specfuse/features/*/; do python3 -m specfuse.loop.lint_plan "$d" | grep -i oracle-reach; done`

- Folders: **120**. Oracle-reach lines, definite or probable: **0**. No real defect was reported and
  none was missed that this probe could show; the expected result in `GATE-01.md` ("none outside this
  feature's own test fixtures") holds.
- The probe covers every folder on disk, including done and abandoned features, which the check skips by
  design (decision 15). The zero therefore shows that the check raises no finding on any feature folder
  in this repository, including this one. It does not show the check would have found a defect in a
  plan that has one; the fixtures do that.
- `python3 -m specfuse.loop.lint_plan --arming .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit`:
  **exit 0**, `OK — … is structurally valid.` Eight pre-existing WARNs (`oracle_env`,
  `produces_driver_helper`) and no oracle-reach line.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, the finding | `OracleReachEndToEndTest` (7 tests: the 0262 shape prints one line naming gate, path, target, producer T06, red-after T04 and T05 and the fix; fix applied prints nothing; path-form oracle red after T01 and T02; passed gate, done feature, existing file and gate without oracle print nothing); `FindingTest` (`test_format_names_every_part`, `test_findings_for_the_0262_shape`) | yes |
| 2, dispatch order and formats | `DispatchOrderTest` (11 tests: two roots, done/blocked_human/abandoned, human and close never red-after, in-progress as pending); `SelectionFormatTest` (glob, `class_name`, `path`, undeclared format, raising config); `TwoFirstUnitsEndToEndTest` through the CLI | yes |
| 3, Python source scan | `SourceScanTest` (module-level absolute and relative imports definite, function-level and class-level not reported, missing top-level class definite, string literal `(probable)`, unparseable and undecodable files skipped); `ConsumerShapeEndToEndTest` through the CLI | yes |
| 4, refusal and the auto-arm veto | `ArmingFlagTest` (definite → `ERROR:` and exit 1; the plain run is WARN and exit 0; probable-only exits 0; clean lists equal); `ArmingEndToEndTest` (3 tests, CLI); `AutoArmVetoTest` (3 tests: `plan_next_lint` `fired` and `would_arm` False on a definite finding, `clean` on fixed drafts, gate 1's finding not returned for gate 2) | yes, with a gap. "`lint()` without `arming` from `rearm.py`, `ids.py` and `evaluate_fix_unit_insertion` returns the same list as on HEAD" is asserted through the CLI's plain run and the clean-fixture equality, not through those three callers; they are unchanged files (diff above) that call `lint(x)` at `rearm.py:354`, `ids.py:680` and `_lint_impl(feature_dir)` at `loop.py:2292`, all default `arming=False` |
| 5, docs and rules | `OracleReachDocsTest` (`test_each_surface_names_the_check_and_the_fix`, `test_copies_are_byte_identical`) | yes |

No clause lacks a test class. `OracleReachDocsTest` asserts needles and byte identity, so it pins that
the surfaces name `specfuse lint --arming`, the skipped-skeleton rule and the check, not that the prose
reads well.

### Flag-scope table: the test that asserts each row

| Code path | Test that asserts it |
|---|---|
| `specfuse lint <dir>` | `OracleReachEndToEndTest` (WARN line, exit 0); `ArmingFlagTest.test_arming_flag_turns_a_definite_finding_into_an_error_and_exit_1` (plain half: `WARN:` and exit 0); `ArmingEndToEndTest.test_without_the_flag_the_same_fixture_warns_and_exits_0` |
| `specfuse lint --arming <dir>` | `ArmingFlagTest.test_arming_flag_turns_a_definite_finding_into_an_error_and_exit_1`, `test_probable_only_finding_exits_0_under_arming`; `ArmingEndToEndTest.test_arming_refuses_a_definite_finding`, `test_arming_is_clean_when_the_oracle_is_reachable` |
| `lint_plan.lint(dir)` in `rearm.py` | asserted by no test at that call site. Partial: `ArmingFlagTest.test_no_finding_gives_equal_lists` (default and `arming=True` lists equal on a clean fixture only) |
| `lint_plan.lint(dir)` in `ids.py` | asserted by no test at that call site (same partial) |
| `_lint_impl` in `evaluate_fix_unit_insertion` | asserted by no test at that call site (same partial) |
| `lint_plan_next_draft(dir, N)` → `plan_next_lint` | `AutoArmVetoTest.test_definite_finding_on_the_next_gate_is_returned_and_vetoes_the_arm`, `test_fixed_drafts_give_neither`, `test_finding_on_gate_1_alone_is_not_returned_for_gate_2` |
| driver plan-next hook (`plan_next_draft_lint` event, `blocking: false`) | asserted by no test. The branch at `loop.py:18301-18321` is unchanged by this feature (`loop.py` is not in the diff) and prints and records whatever `lint_plan_next_draft` returns; `tests/test_validate_event_driver_types.py` lists the event type only |
| `specfuse lint --closing` | asserted by no test. `lint_plan.main` returns `main_closing(feature_dir)` before it calls `lint()`, so the structural lint, and with it oracle-reach, is not reached (read at `lint_plan.py:2824-2826`); this close's own `--closing` run below printed no oracle-reach line |
| `verify()` per-attempt oracle run | asserted by no test. `loop.py` is not in the feature's diff |

Three of the nine rows have a test (`lint <dir>`, `--arming`, `lint_plan_next_draft`). Six are asserted by
no test at the call site the row names: `rearm`, `ids` and the fix-unit insertion (each with only the
partial above), the hook event, `--closing` and `verify()` (none). For all six the code was read against
the row and agrees, and four of them (`rearm`, `ids`, the hook, `verify()`) sit in files this feature did
not touch.

## What the loop did NOT verify

- **A real `/arm-gate` run with `--arming` on a later feature** (`PLAN.md` post-merge checklist, first
  line). The skill text is pinned by needles; no session armed a gate and ran the flag, so whether a
  finding on a real plan is real, and how often the flag reports one, is unobserved.
- **A real `auto` arm withheld by a definite finding** (second post-merge line). `AutoArmVetoTest` calls
  `lint_plan_next_draft` and `evaluate_arm_predicate` on fixtures in a temporary directory; no driver ran
  a `plan-next`, printed the hook's line, wrote the `plan_next_draft_lint` event with a finding, or
  withheld an arm. That a clean draft still arms in a live driver was not observed either.
- **Known limits (`PLAN.md` decision 23, recorded there as limits, not defects).** None is a finding of
  this close and none was exercised here:
  - a case whose file has landed but whose behaviour a later unit implements (a new function in the
    existing `loop.py`): the check sees files, not behaviour, so the consumer's four functional cases are
    caught only when their test files or asserted paths are produced by later units;
  - the first unit's own imports and literals in an oracle file it creates, at arm time, because the file
    does not exist yet (a lint re-run after that unit sees them);
  - imports in any language but Python (decision 14 draws the line at path tokens and the declared
    `narrow_selection` format);
  - a shell oracle whose script exists but calls behaviour a later unit adds;
  - a failure cascade when an earlier producer blocks (decision 7 reads every unit as passing);
  - from decision 8, a skeleton that creates the file but leaves a case red instead of skipped.
- **The driver stopped on the new check in a live run.** The check's finding set on a correct plan is
  zero by construction and by the 120-folder probe; whether it stays zero on a consumer's plans is
  unobserved.
- **Mutation probes.** This close made no substitution in the source to see which clause wording the
  tests miss, so proof gaps beyond those found by reading the tests are unknown.
- **The red half of each "red first" criterion** (see Measurements).
- **The full broad tier in this session.** The driver's record at this tree was cited, not re-run.
- **Why `coverage` failed in the first broad run.** Its signature was `no_gate_marker`; the second run was
  green after a guard-test fix and nothing here identifies a coverage cause.

## Consumer-visible contract changes

Added and changed; one changelog entry,
`changelog.d/FEAT-LOOP-2026-0265-specfuse-lint-now-warns-for-a-gate-whose.md`, written with
`python3 -m specfuse.loop.changelog_fragments add`, tracing to `FEAT-LOOP-2026-0265` and citing #3839.

1. `specfuse lint <feature-dir>` prints an oracle-reach line, `WARN: <gate>: oracle-reach: …`, for a gate
   (status not `passed`, in a feature not `done` or `abandoned`) whose `feature_oracle` needs a file a
   later unit produces (added). The exit code is unchanged.
2. `specfuse lint --arming <feature-dir>` (added): each definite oracle-reach finding is an `ERROR:` line
   and the lint exits 1; probable findings (a string literal naming the path) stay WARN. Every other check
   reports as without the flag.
3. `lint_plan.lint(feature_dir, *, arming: bool = False)` (added keyword); the default returns the list it
   did before.
4. `lint_plan_next_draft(feature_dir, N)` (changed): it also returns gate N+1's definite oracle-reach
   findings, so `evaluate_arm_predicate` reports `plan_next_lint` fired and `would_arm` False, and the
   driver's `plan_next_draft_lint` event carries them. A `plan-next`-drafted gate with a definite finding
   is no longer armed under `auto`; it waits for `/arm-gate`.
5. `specfuse/loop/oracle_reach.py` (added) and its entry in `arm_eval.JUDGE_MODULES` (changed).
6. `planning-discipline.md` §6 "The oracle passes after every unit", the GATE template's `Arming
   discipline` bullet, `/arm-gate` step 3, `/draft-feature`, `/authoring-work-units` §14 and
   `docs/methodology.md`'s `feature_oracle` entry (added, in canonical and packaged or vendored copies).

**Upgrade effect to read before release.** A gate armed by hand is unaffected except for a printed WARN.
A `plan-next` draft with a definite finding, which `auto` used to arm, now waits for a person: that is
the intended change, and it hands the decision to an operator rather than refusing anything.

## Cost analysis

The gate is held to `full` because it went off plan (`close_profile` reports: gate 1 off plan). The cause
is in `events.jsonl`, not in the spend.

| Unit | `planned_cost_usd` | `cost_usd` (`task_completed`) | Attempts |
|---|---|---|---|
| T01 | 3.00 | 0.6292 | 1 |
| T02 | 2.50 | 0.4653 | 1 |
| T03 | 2.50 | 0.4774 | 1 |
| T04 | 2.50 | 0.4601 | 1 |
| T05 | 2.00 | 0.2399 | 1 |
| Substantive total | 12.50 | **2.2719** | 5 |
| G1-CLOSE (this session) | 5.00 | not yet recorded | 1 |
| `PLAN.md` `planned_cost_usd` | 17.50 | | |
| `GATE-01.md` `cost_budget_usd` | 22.50 | | |

Spend on the five substantive units is $2.27, 18% of their $12.50 plan and 13% of the feature's $17.50;
no unit came near its plan and none needed a second attempt. The figure is the sum of each unit's
`attempt_outcome` and `task_completed` `cost_usd` (the two agree unit by unit; `cumulative_cost_usd`
equals `cost_usd` for each, so no unit carries an earlier cost). It is the agent sessions only. It omits
this close and the judge session, neither of which has an event yet, and the driver's own gate runs, which
have no `cost_usd`. `events.jsonl` has 283 lines: 81 `gate_result`, 80 `gate_started`, 80 `gate_finished`
(the per-attempt oracle and lint gates), 6 `agent_session_started`, 5 `agent_session_finished`, 5
`task_started`, `attempt_outcome` and `task_completed`, 4 `driver_staleness_detected`, 3
`driver_build_pinned`, 2 `broad_run_result`, 2 `human_escalation`, 2 `terminal_judge_editing_evaluated`,
and one each of `arm_predicate_evaluated`, `broad_run_reused` and `terminal_judge_editing_acknowledged`.
The wall-clock cost is larger than the dollars: the two broad runs took about 17 minutes each and the
close waited on an operator acknowledgment from 2026-12-30 to 2027-01-01.

### Failure-class breakdown

- **Broad-run failure, `tests` and `coverage` (first broad run, 2026-12-30T01:42Z; one
  `human_escalation`, `broad_run_gate_failure`).** The `tests` failure was
  `tests/test_no_pytest_subprocess.py`: it flags any string literal containing `-m pytest`, and the
  oracle-reach tests pass a consumer's pytest `feature_oracle` to the lint as text. No unit's
  `runs_tests:` named that guard, so each unit's narrow tier stayed green. Commit `04f30862` allowed
  those tests, outside any unit; `511180ba` reopened the gate; the second broad run was green. Failure
  signature `(failures=1,`. The `coverage` failure (`no_gate_marker`) cleared with the same tree change
  and its cause is not identified here.
- **Judge-editing terminal halt (`judge_editing_terminal`, the second `human_escalation`).** Expected:
  `PLAN.md` decision 21 predicted it. It cost operator time, not attempts, and the operator acknowledged
  it on 2027-01-01.
- **`driver_staleness_detected` x4 (`driver_restart_required`, `halted: false`).** Each names the driver
  modules a unit had just changed (`oracle_reach.py`, `lint_plan.py`, `arm_eval.py`). No halt, no lost
  attempt.

`specfuse lint --closing` on this folder, run after the files in this section were written: see the
`RESULT` block for the exit code.
