<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0258, heartbeat outcome findings

## Gate 1

## Verdict

`met` (advisory). No probe or reading found the code contradicting a clause, and every clause has
a test class. Two boundary substitutions survive with correct code (`FOLLOW-UPS.md`).

## Measurements

Run in this close unless a line says otherwise. No git command was typed. Probe scripts and the
mutated copy lived under `$TMPDIR`; no source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 23

The four "red first" criteria (T01#1, T02#1, T03#1, T04#1) were re-measured only for their
passing half; that the tests failed before the change was not re-run, and they are recorded
`unverified` in `GATE-01-CRITERIA.md`. T05#1 rests on the human unit's evidence.

### feature_oracle: PASS

`python3 -m unittest tests.test_heartbeat_outcome -v -b`: exit 0, `Ran 26 tests`, `OK`, no skips.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest` on `test_heartbeat_outcome`, `test_lint_monitoring_heartbeat_keys`, `test_heartbeat_adapter`, `test_heartbeat`, `test_heartbeat_early_firing`, `test_heartbeat_ingestion_lag`, `test_heartbeat_emission_contract`, `test_app_insights_adapters`, `test_app_insights_query_schema_check`, `test_app_insights_workspace_schema`, `test_monitor_cli`, `test_scaffold_data_in_sync` (all under `tests.`), `-b` | exit 0, `Ran 133 tests`, `OK (skipped=1)`; the one skip is the opt-in live-workspace class |
| every `tests/test_lint_monitoring*.py` module, `-b` | `Ran 66 tests`, `OK` |
| `grep -c skip tests/test_heartbeat_outcome.py tests/test_lint_monitoring_heartbeat_keys.py` | `0` and `0`: no `unittest.skip` survives in either file |
| `python3 -m specfuse.loop.lint_monitoring .specfuse/monitoring.yml.example` | exit 0 |
| `diff` of each scaffold and packaged copy: `design-for-diagnosis.md`, `monitoring-schema.md`, `monitoring.yml.example` | exit 0 each |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |

The full suite, bats suites and other `tier: broad` gates were not run by this session. The
driver's broad run of 2026-12-13 15:40 (`GATE-01.md`, `events.jsonl`) reports every gate `ok`.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, no outcome values, no change | `NoOutcomeValuesTest`, `HeartbeatQueryTest` | yes |
| 2, `failing-schedule` | `FailingScheduleTest` | yes |
| 3, `stuck-tick` | `StuckTickTest` | yes; one boundary gap |
| 4, `no-recent-success` | `NoRecentSuccessTest` | yes; one boundary gap |
| 5, findings | `OutcomeContextTest`, `FailingScheduleTest` | yes |
| 6, configuration | `IngestionLagTest`, `HeartbeatKeyLintTest` (`tests/test_lint_monitoring_heartbeat_keys.py`), `TestRuleDocumentsTheContract` (`tests/test_heartbeat_emission_contract.py`) | yes |
| 7, live parse | `TestBuiltInQueriesRunAgainstLiveWorkspace`, T05 evidence | yes, by the human unit |

For clause 6, the text of `monitoring-schema.md` (keys and finding classes) and the rule's
"empty means unknown" and "lag by one tick" sentences were checked by reading; no test asserts
that wording.

T05's evidence (2026-12-13, on this branch after T01–T03): the live class ran against the
consumer's Log Analytics workspace, `Ran 1 test`, `OK`, not skipped. The later unit, T04, lists
no adapter change.

### Feature-level re-run through the CLI's adapter construction

A `monitoring.yml` carrying all three new keys linted clean (`[]`). Its `check` mapping was passed
to `specfuse.monitor.cli._build_adapter` with a stub transport returning one row with seven-digit
fractions. The adapter filed `failing-schedule`, `stuck-tick` and `no-recent-success`, each with
signature `heartbeat:job` and the declared thresholds in its context.

### Mutation probe

One text substitution each in a copy of the tree, then `test_heartbeat_outcome` and
`test_lint_monitoring_heartbeat_keys`.

| Substitution | Result |
|---|---|
| `failures >= limit` to `>` | caught |
| drop `limit > 0` | caught |
| default limit 1 to 2 | caught |
| unparseable `lastFinishedAt` read as unfinished | caught |
| `finished >= started` to `>` | **survives** |
| `expected > started` to `>=` | caught |
| expected firing taken one second before the event | caught |
| `success_within` comparison `>` to `>=` | **survives** |
| `ingestion_lag` ignored | caught |
| lag sentence reworded | caught |
| lint accepts a boolean limit | caught |
| lint skips `success_within` | caught |
| query uses `take_any` in place of `arg_max` | caught |

## What the loop did NOT verify

- Findings from real outcome data. No generated job's failure or hang was observed; this is the
  `PLAN.md` post-merge checklist.
- Clause 7 is not in this list for a skip: T05 reports the live class ran and passed. The close did
  not re-run it.
- The live query with a `function` on a target. The live class builds the heartbeat query from the
  component name alone, so the `AppRequests` join variant was not parsed live with the new columns
  in front of it.
- `stuck-tick` on a timer host that logs a tick a hair before its instant (#3564). Probe: previous
  tick started 10:00:00.050, unfinished, event at 10:59:59.999 files nothing, while an event at
  11:00:00.050 files `stuck-tick`. This matches clause 3 as worded ("at or before the event's
  time"); `HEARTBEAT_EARLY_FIRING_TOLERANCE` is not applied to this condition.

## Consumer-visible contract changes

All added; one changelog entry each.

1. `failing-schedule` finding class.
2. `stuck-tick` finding class.
3. `no-recent-success` finding class.
4. `ingestion_lag` heartbeat target key.
5. `max_consecutive_failures` heartbeat target key.
6. `success_within` heartbeat target key.
7. Optional outcome values on `ScheduleHeartbeat` in `design-for-diagnosis.md`.

The operator chose these behaviours in the drafting interview (`PLAN.md`, Decisions). No separate
acknowledgment of this final list is recorded.

**Upgrade effect to read before release.** `failing-schedule` is on by default. `GATE-01.md`'s
arming note says no event carries outcome values today, while `PLAN.md` says generated scheduled
jobs now emit them. If they do, a consumer running such jobs gets this finding on upgrade without
changing configuration. The default itself is `PLAN.md` decision 5.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 4.00 | 0.78 | 2 (0.50 refused `produces_not_in_diff`, 0.28 passed) |
| T02 | 4.00 | 0.40 | 1 |
| T03 | 3.00 | 0.32 | 1 |
| T04 | 2.50 | 0.26 | 1 |
| T05 (human) | 0.00 | 0.00 | 0 |
| G1-CLOSE | 5.00 | not yet recorded | 1 |
| **Total** | **18.50** | **1.75 before the close and judge** | |

The implementation units used 1.75 of 13.50 planned. The gate budget is 24.00.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| `produces_not_in_diff` | 1 | T01 attempt 1 |
| broad-run `tests` (with `coverage` not reached) | 1 | 14:53 run: `test_missing_azure_identity_is_diagnosed_not_a_raw_importerror` raised nothing. The same tree passed at 15:13. Likely cause (inferred, not recorded): the Azure SDK installed into `.venv` for T05. The four tests of that module pass now. |

Halts that were not failures: the T05 human step, and the terminal judge-editing stop over T04's
rule edits, cleared by the operator's `judge_edit_acknowledged`.
