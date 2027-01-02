<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0271, a unit's recorded cost covers every attempt

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Each of the five clauses in `GATE-01.md` has a test class that
asserts it, the feature's oracle and the five unit test modules pass at this tree, and no `unittest.skip`
survives in any of them. Reading the code and the docs against each clause found nothing that contradicts
one. Three proof gaps, none of which changes a clause's outcome under `GATE-01.md`, are recorded in
`FOLLOW-UPS.md`. The larger caveat is about what the feature's own run could show: no attempt of this
feature ran under a driver that had its `usage_partial` marker, and none of its units hit a dead driver
process, so the feature's `events.jsonl` confirms the invariant but does not exercise the recovery
(`## What the loop did NOT verify`).

## Measurements

Run in this close (attempt 1) at `06eb514a`, the tree the driver's broad-run record covers. No source,
test or doc file was edited by the close; the only files it writes are this one, `FOLLOW-UPS.md`,
`LEARNINGS-pending.md`, `GATE-01-CRITERIA.md`, one changelog fragment and the close unit's `verdict:`. The
sandbox denies writes to `~/.claude/session-env`, which every `loop.run`-based test needs (T04's forward
note), so each test command ran with `HOME` set to a directory under `$TMPDIR`.

carried forward: 0 criteria, re-measured: 20

### feature_oracle: PASS

`python3 -m unittest tests.test_unit_cost_oracle -v -b`, exit 0: `Ran 9 tests ... OK`. The nine tests are
`DeadProcessCostRecoveredTest` (2), `RecoveryIsIdempotentTest` (5), `PartialUsageMarkedTest` (1) and
`CloseToldRecordedCostTest` (1).

### Other oracles

- The five unit modules and the module the gate's `TestParseClaudeJsonOutput` pin lives in:
  `python3 -m unittest tests.test_unit_cost_settled tests.test_usage_partial tests.test_close_recorded_cost
  tests.test_unit_cost_docs tests.test_cost_tracking -b`, exit 0: `Ran 43 tests ... OK`.
- `grep -n -i skip` over `tests/test_unit_cost_oracle.py`, `tests/test_unit_cost_settled.py`,
  `tests/test_usage_partial.py`, `tests/test_close_recorded_cost.py` and `tests/test_unit_cost_docs.py`,
  exit 1 (no match): no skip, `unittest.skip` or `skipTest` survives anywhere in the feature's tests.
- The broad run at this tree is the driver's record, not re-run here: `tests`, `lint`, `security`,
  `coverage`, `leak-scan`, `changelog-fragments` and the other 12 gates, `ran_at
  2027-01-01T17:46:10.599343+00:00`, `ok: true`, `failing: []` (`GATE-01.md` `broad_run`). The close suite
  declares none. The `runs_tests:` modules the units' criteria name are inside that full run.
- The five units' result files report the narrow tier green at the time each unit passed, and the first
  broad run failed (`Failure-class breakdown`); only the later green record is cited here.

### The invariant, on this feature's own `events.jsonl`

For each implementation unit, `task_completed.cumulative_cost_usd` against the sum of its
`attempt_outcome` `cost_usd` (read with a script over `events.jsonl`, not by eye):

| Unit | `attempt_outcome` costs (USD) | Sum | `task_completed.cumulative_cost_usd` | Holds |
|---|---|---|---|---|
| T01 | 0.553085 (passed) | 0.553085 | 0.553085 | yes |
| T02 | 0.494490 (blocked), 1.246995 (passed) | 1.741485 | 1.741485 | yes |
| T03 | 0.702717 (passed) | 0.702717 | 0.702717 | yes |
| T04 | 0.651896 (passed) | 0.651896 | 0.651896 | yes |
| T05 | 0.376235 (passed) | 0.376235 | 0.376235 | yes |

It holds for all five. T02 is the only one with a re-arm (`re_arm_dispatched` at 16:41:56 after the
agent-reported block), so it is the one case here where `fold_cumulative_on_rearm` and the new code both
act, and its $0.49 cycle is in `cumulative_cost_usd`. Two limits on what this shows. T01's
`task_completed` carries none of the new fields: the driver that ran it was pinned at a tree before T01's
own change (`driver_build_pinned`, `07045d15`). T02 to T05 ran under the build pinned at 16:41:56
(`619668e8`); `git grep` on that tree finds `recovered_cost_usd` and `cost_settled_through` in
`specfuse/loop/loop.py` and no `usage_partial`. T02 to T05's `task_completed` events do carry
`last_attempt_cost_usd` and `recovered_cost_usd: 0`, and none of the five has a recovered attempt.

### `usage_partial` attempts in this gate

None: no `attempt_outcome` in `events.jsonl` carries `usage_partial` (0 of 6). The driver's `## Recorded
cost` section says the same ("0 attempts are marked `usage_partial`"). This is not evidence that every
session's usage was read in full: the marker did not exist in any build that ran these attempts (above).

### The `## Recorded cost` section on a real close

This close received the section, so its rendering on a real run is checked against `events.jsonl`: T01 1
attempt $0.55 (planned $3.00), T02 2 attempts $1.74 ($3.00), T03 1 attempt $0.70 ($2.50), T04 1 attempt
$0.65 ($3.00), T05 1 attempt $0.38 ($2.00). Each matches the table above to the cent. Its "0 attempts are
marked `usage_partial`" line matches the events. A close with a partial or recovered attempt has still
only been seen in `CloseToldRecordedCostTest` and `RecordedCostSectionTest`.

### Per clause

Each clause's test class, run in the commands above.

| Clause | What it says | Test class (file) | What it asserts |
|---|---|---|---|
| 1. A dead process's attempts are counted | `task_completed` 1.75 / 1.75 / last 1.03 / recovered 0.72, one `recovered_attempts` entry; frontmatter `cost_usd` 1.75 and a `cost_settled_through`; no dead attempt gives 0.0, `[]`, last = final attempt | `DeadProcessCostRecoveredTest` (`tests/test_unit_cost_oracle.py`) | both halves, with the fixture's $0.72 and $1.03 |
| 2. Nothing is counted twice | `cumulative_cost_usd` = sum of `attempt_outcome` costs in five cases; absent marker plus `re_arm_dispatched` recovers only what follows; the marker is stamped on a zero-cost write | `RecoveryIsIdempotentTest` (`tests/test_unit_cost_oracle.py`): two dead processes then a pass, block/re-arm/pass, re-armed cycle that died, two restarts with no attempt between, the #3871 in-process retry. `MarkerAbsentRuleTest`, `InFlightWriteCarriedTest`, `LateOutcomeNotRecountedTest` (`tests/test_unit_cost_settled.py`) | the invariant in each case; the floors; a zero-cost write stamps `cost_settled_through` (`test_zero_cost_outcome_still_stamps_the_marker`) |
| 3. An under-read session says so | `no_envelope`, `no_total_cost`, `tokens_not_running_total`; none on a complete envelope or with tracking off; `parse_claude_json_output` still returns `None` usage; `events_stats.collect` leaves the first two out and counts `cost_unread` | `PartialUsageMarkedTest` (`tests/test_unit_cost_oracle.py`, real `dispatch`, stubbed CLI, `no_envelope` only); `UsagePartialReasonTest`, `EventsStatsCostUnreadTest` (`tests/test_usage_partial.py`); `TestParseClaudeJsonOutput` (`tests/test_cost_tracking.py`, not edited by this feature) | each reason on its input; unmarked for a complete envelope, a `modelUsage` at most 2x, an unexpected `modelUsage` shape and tracking off; passed and failed unread attempts excluded; a `tokens_not_running_total` attempt kept |
| 4. The close counts and names them | `## Recorded cost` on `close` and `close-intermediate`, each unit's attempts, summed cost (recovered included), plan; partial attempt by unit, attempt and reason, with what it leaves untrusted; none on an implementation unit; `unit_cost_rows` the same figures | `CloseToldRecordedCostTest` (`tests/test_unit_cost_oracle.py`, end to end through `loop.run`, terminal close); `RecordedCostSectionTest` (`tests/test_close_recorded_cost.py`: `close-intermediate`, implementation empty, each reason, `unit_cost_rows`) | the section's lines and the $1.75 recovered sum |
| 5. Docs and rules | methodology §2.1 lists `cost_settled_through` as driver-owned; per-attempt section names `usage_partial` and its reasons; re-arm section names the new fields and the recovery; `close-discipline.md` tells a close to name partial attempts and not present an unread figure as the spend; `WU.template.md` documents `cost_settled_through`; packaged copies byte-identical | `UnitCostDocsTest` (`tests/test_unit_cost_docs.py`) | names present anywhere in each file; the three canonical/packaged pairs byte-identical. It does not check placement in §2.1, `recovered_attempts`, or the close-rule sentence (`FOLLOW-UPS.md`); a read of `docs/methodology.md` (lines 192, 545-549, 724, 735-739) and `.specfuse/rules/close-discipline.md` (line 95 on) found each as the clause says |

`GATE-01-CRITERIA.md`: the 20 entries are each recorded `narrow`, `pass`, attempt 1, at `06eb514a`, from the
module commands above. "Red first" criteria record the test now passing; that each failed before its unit's
source edit is the unit's own evidence (T02 and T03 result files), not re-run here.

### Flag-scope table (`GATE-01.md`), row by row

| Code path | Test that asserts it, or none |
|---|---|
| `dispatch()`, tracking on, no usage parsed: `no_envelope` | `PartialUsageMarkedTest` (real `dispatch`); `UsagePartialReasonTest.test_non_json_session_output_marks_no_envelope`, `test_non_object_or_empty_envelope_marks_no_envelope` |
| `dispatch()`, tracking off | `UsagePartialReasonTest.test_cost_tracking_off_is_unmarked` |
| `parse_claude_json_output`: `no_total_cost`, `tokens_not_running_total`, `None` where it is today | `UsagePartialReasonTest` (`test_envelope_without_numeric_cost_marks_no_total_cost`, `test_model_usage_over_twice_usage_marks_tokens`, `test_model_usage_at_most_twice_usage_is_unmarked`, `test_unexpected_model_usage_shape_is_treated_as_absent`); `TestParseClaudeJsonOutput` pins the `None` returns |
| `emit_attempt_outcome`: the keys only when the marker is set | `UsagePartialReasonTest._assert_unmarked` on the emitted payload (`test_complete_envelope_is_unmarked` and the others) |
| `is_zero_token_attempt`: not affected | `UsagePartialReasonTest.test_no_envelope_usage_is_not_a_zero_token_attempt` |
| judge session usage (`run_judge_session`, `fold_judge_usage`): out of scope | none; no test asserts it is untouched |
| `specfuse/agent/invoke.py` parser: out of scope | none; no test asserts it is untouched |
| `events_stats.collect` | `EventsStatsCostUnreadTest` (both reasons through a passed attempt; a failed unread attempt out of waste; `tokens_not_running_total` kept) |
| `cost.wu_lifetime_cost_usd`, gate budget brake, `arm_eval`: not affected | none asserts "an unread cost is 0 either way"; the existing tests for those modules passed in the broad run |
| `run()` dispatch start seeds `cum_usage` | `DeadProcessCostRecoveredTest`, `RecoveryIsIdempotentTest`, `MarkerAbsentRuleTest`, `InFlightWriteCarriedTest`, `LateOutcomeNotRecountedTest` |
| `write_cost_to_wu` stamps `cost_settled_through` | `MarkerAbsentRuleTest.test_zero_cost_outcome_still_stamps_the_marker`; `DeadProcessCostRecoveredTest` (`assertIn("cost_settled_through", fm)`) |
| `fold_cumulative_on_rearm`: not affected | none asserts it directly; `RecoveryIsIdempotentTest.test_block_rearm_then_a_pass` and the `rearmed_cycle` case pass through it, and T02's own `events.jsonl` does |
| `gate_eval` per-unit cost ratio: input only | none; no test runs `gate_eval` over a frontmatter `cost_usd` that includes a recovered attempt (`FOLLOW-UPS.md`) |
| `prepare_unit_dispatch`, `close` / `close-intermediate` | `CloseToldRecordedCostTest`, `RecordedCostSectionTest` |
| `prepare_unit_dispatch`, any other type | `RecordedCostSectionTest.test_intermediate_close_is_the_same_and_implementation_is_empty` (implementation only; `plan-next` and other types are not asserted) |

### Mutation probes

Not run in this close. `GATE-01.md` says how a probe counts; it does not require one, and none of the five
acceptance criteria asks for one. What stands in for a probe is the red-first evidence in the T02 and T03
result files (each new test failed on the unedited source, for example `0.9 != 1.2` and `[2.0, 0.0] !=
[2.0]`), and that is the unit's evidence, not this close's.

## What the loop did NOT verify

- **A real killed driver process.** "A dead process" is simulated two ways: events written into a fixture's
  `events.jsonl` before `loop.run` (`DeadProcessCostRecoveredTest`), and an in-process `BaseException`
  (`_Died`) that unwinds `loop.run` (`RecoveryIsIdempotentTest`). No test sends a signal to a driver, leaves a
  worktree in the state a kill leaves, or restarts a real process. PLAN.md's post-merge checklist item 1
  (Ctrl-C after a first failed attempt, re-run, compare `recovered_cost_usd`) stays open.
- **A real envelope's `modelUsage` shape, and decision 3's 2x factor.** Every `modelUsage` in the tests is
  one the tests wrote (`{"model-N": {"outputTokens": n}}`). The driver has never read a real one: the
  installed CLI's field description and one repository's corpus (25 of 891 events) are the evidence for the
  shape and the factor, and neither was re-checked here. A different real shape is treated as absent
  (`test_unexpected_model_usage_shape_is_treated_as_absent`), which would leave `tokens_not_running_total`
  silent, not wrong. PLAN.md post-merge checklist item 2 stays open.
- **Decision 9's limits, each a known limit, not a defect.** None of the four is asserted as a limit by a
  test (the last has a related test).
  1. An attempt killed before its `attempt_outcome` was flushed leaves no record and cannot be recovered
     ([FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE]).
  2. A gate revert that removes events takes their cost with it ([FEAT-LOOP-2026-0104/G1]).
  3. History is not re-priced (S3); no recorded event was changed.
  4. A re-armed unit last settled before this feature uses decision 1's marker-absent rule; the rule itself
     is tested (`MarkerAbsentRuleTest`), and what it does on a real consumer's old events is not.
- **A cost the feature named but did not cover: the unplanned-contract-change halt.** T02's forward note:
  that halt emits no `attempt_outcome` for its attempt, so the attempt's cost is in no event and
  `unit_cost_rows` cannot see it. This is outside decision 9's list and no test asserts it either way
  (`FOLLOW-UPS.md`).
- **Any `usage_partial` attempt on a real session.** The marker did not exist in any driver build that ran
  this feature's units, so none of the feature's own 6 attempts was checked for under-reads. Only
  `PartialUsageMarkedTest` drives the real `dispatch`, and only for `no_envelope`; `no_total_cost` and
  `tokens_not_running_total` are asserted at `dispatch` with a mocked `subprocess.run`.
- **A recovered attempt on a real run, in the feature's own events.** `recovered_cost_usd` is 0 on T02 to
  T05 and absent on T01. The recovery path ran only on fixtures.
- **Consumers of the new figures.** `eta.py`, `gate_eval.py` and the dollar cap were read by the plan (PLAN.md
  decision 2) and not re-read here. The judge-session usage and `specfuse/agent/invoke.py`'s parser are out of
  scope (S3) and unchanged; a judge's or an agent's own under-read usage is still unmarked.
- **A consumer's next close.** PLAN.md post-merge checklist item 3 (read a consumer close's `## Recorded
  cost` and check it names every `usage_partial` attempt) stays open.
- **Mutation probes**, as above.

## Consumer-visible contract changes

- `task_completed` payload: `cost_usd` now covers every attempt of the current re-arm cycle, including
  attempts a dead driver process flushed; `cumulative_cost_usd` is therefore the lifetime total. New
  additive fields `last_attempt_cost_usd`, `recovered_cost_usd` (0.0 when nothing was recovered) and
  `recovered_attempts` (`{timestamp, attempt, outcome, cost_usd}`, empty when none). The field name
  `cost_usd` keeps its name and changes its value for a unit that had a dead process's attempt.
- `attempt_outcome` payload: optional `usage_partial: true` and `usage_partial_reason` (`no_envelope`,
  `no_total_cost`, `tokens_not_running_total`), absent when usage was read in full or cost tracking is off.
- Work-unit frontmatter: the driver-owned `cost_settled_through` timestamp, stamped by `write_cost_to_wu`
  on every outcome that records cost, including a zero-cost one; the frontmatter `cost_usd`, token counts
  and `duration_seconds` now include recovered attempts.
- Close prompts: `close` and `close-intermediate` units get a `## Recorded cost` section; `cost.unit_cost_rows`
  is the reader behind it. `.specfuse/rules/close-discipline.md` (and its packaged copy) tells a close to
  state the partial count in `## Cost analysis`, name each one and not present an unread figure as the spend.
- `events_stats.collect`: attempts marked `no_envelope` or `no_total_cost` are left out of passing costs and
  waste, and counted per unit type as `cost_unread`, which changes the medians planning floors and
  `policy_proposals` read.
- `gate_eval`'s per-unit cost ratio for auto-close reads the corrected frontmatter `cost_usd`; a unit that
  really overran through a dead process can now leave auto-close off.
- `docs/methodology.md` §2.1 and the per-attempt outcome and re-arm sections, and
  `templates/WU.template.md`, document the above; every packaged copy is byte-identical to its canonical file.

One changelog entry, `changelog.d/FEAT-LOOP-2026-0271-a-unit-s-task-completed-now-carries-its.md`, class
`changed`, written with `python3 -m specfuse.loop.changelog_fragments add` and citing #3885.

## Cost analysis

Actuals are `cost_usd` on `attempt_outcome` events in `events.jsonl`, which agree with each
`task_completed.cumulative_cost_usd` (the invariant table) and with the driver's `## Recorded cost` section.

**Partial attempts: 0 of 6.** No attempt is marked `usage_partial`, so no figure below is an unread figure by
the marker's own definition. The marker did not exist in the build that ran any of them, so "none" means none
were marked, not that each was read in full.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 3.00 | 0.55 | 1 |
| T02 | 3.00 | 1.74 (0.49 blocked + 1.25 passed) | 2 |
| T03 | 2.50 | 0.70 | 1 |
| T04 | 3.00 | 0.65 | 1 |
| T05 | 2.00 | 0.38 | 1 |
| Units subtotal | 13.50 | 4.03 | 6 |
| G1-CLOSE | 5.00 | not yet recorded; this run | 1 (this one) |
| **Feature** | **18.50** | **4.03 before this run** | |

The unit plans add up to 13.50 and, with the close's 5.00, to 18.50, matching `planned_cost_usd` in
`PLAN.md`; the gate budget is 21.50. Spend so far is 4.03, 30% of the units' plan and 22% of the feature's.
This run's own cost is not in `events.jsonl` when this is written; at the close's full 5.00 the feature
would reach 9.03, under both the plan and the budget. The off-plan spend is T02's first attempt (0.49), which
ended as `agent_reported_blocked` and was re-armed by the operator after decision 1 was amended, and nothing
else: the operator's broad-run repair (`a7584f8b`) ran outside any unit and is not in `events.jsonl`'s
unit costs. The units ran at 18% to 58% of plan; four of five sit in decision 12's $0.2-0.8 band, and T02's $1.74 is its two attempts together. The
gate's off-plan signal (`loop.reflection_required`) held this close to `full` from `light`.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| a design rule the plan got wrong, found by the unit that implemented it | 1 | T02's first attempt (`agent_reported_blocked`, $0.49) found two defects in decision 1: the `undeclared_driver_edit` refusal commits a cost and marker while the unit stays in flight, and four sites stamp the marker before the terminal outcome exists. The agent made no edit and escalated as the unit's trigger required; decision 1 was amended (`376bdf9d`) and T02 re-armed. Cost: one attempt and one operator round trip. |
| broad-run `tests` failures the narrow tier could not see | 4 failing tests, 3 causes | The first broad run (17:16 UTC) failed `tests` with 2 failures and 2 errors, `human_escalation` `broad_run_gate_failure`, no attempt charged: `test_wu_template_renders_lintable` (`WU.template.md` 74 lines against a 70-line ceiling), `test_attempt_outcome_contract` (T05's `usage_partial_reason` table read as undocumented outcomes) and two `test_close_suite_told` errors (read to the end of the close prompt and picked up T04's new section). Repaired outside any unit in `a7584f8b`; the later broad run is green. |

All three broad-run causes are in modules outside every unit's `produces:`, `runs_tests:` and
`changed_path_map` selection at the time the unit passed, which is what the once-per-gate broad run is for.
The first class is a plan defect, not a code or test defect: the rule read correctly until the unit had to
make it work against the commit points the code really has.

## Retrospective

The two findings above are the whole of what this gate taught. Both are staged as pending learnings
(`LEARNINGS-pending.md`), not written to `LEARNINGS.md`, under `autonomy_default: auto`.
