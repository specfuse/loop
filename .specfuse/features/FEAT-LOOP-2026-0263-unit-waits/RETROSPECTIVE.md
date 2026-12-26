<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0263, a unit can wait on a time or a check

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All seven clauses hold on the current tree: each has a test
class that asserts it, no `unittest.skip` survives, and no probe or reading showed the code
contradicting a clause. The mutation probes found proof gaps with correct code. `GATE-01.md` says a
gap like that is a follow-up and does not by itself make the verdict `not_met`, so they are in
`FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, from the repository root with the checkout's `.venv` active, exit codes
read directly. HEAD was `811da399338708cdcbd64580fdac5e6d47ba0e6b` plus this close's own
uncommitted edits (this file, `FOLLOW-UPS.md`, `LEARNINGS-pending.md`, `GATE-01-CRITERIA.md`, the
close unit's `verdict:` line, seven `changelog.d/` fragments). None of those touch a path in any
criterion's `covers:`. The test commands ran outside the sandbox: `loop.run()` writes under the
user's Claude config directory, which the sandbox refuses. No git command was run by this session
except read-only `git rev-parse` and `git diff main` to read the change. Mutation probes ran in
scratch copies of the tree under `$TMPDIR`; no source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 33

`GATE-01-CRITERIA.md` carries 33 criteria (T01#1 to T07#3), all `unverified` on entry. None was
carried from an earlier attempt. The seven "red first" criteria (T01#1, T02#1, T03#1, T04#1,
T05#1, T06#1, T07#1) were re-measured only for their passing half: the module or classes named run
green. That each test failed before the change was not re-run, and those seven stay `unverified`.
The other 26 are `pass`, each with its oracle command in the file.

### feature_oracle: PASS

`python3 -m unittest tests.test_unit_waits -v -b` (the gate's `feature_oracle`): exit 0, `Ran 38
tests`, `OK`, no `skipped=` marker.

### Other oracles

| Command | Result |
|---|---|
| the five unit-waits modules together (`tests.test_unit_waits`, `tests.test_unit_waits_deciders`, `tests.test_unit_waits_reporting`, `tests.test_lint_unit_waits`, `tests.test_unit_waits_docs`) with `-v -b` | exit 0, `Ran 105 tests`, `OK` |
| `grep -ci skip` over that `-v` output | `0` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|@skip\|skipTest\|expectedFailure"` over the five modules | two matches, both `self.skipTest("fixture absent")` in `tests/test_lint_unit_waits.py` (lines 102 and 116, inside `RegressionTest`). No `unittest.skip` decorator. Neither guard fired: `RegressionTest` ran 3 tests, `OK`, no `skipped=`, because `FEAT-LOOP-2026-0001-health-endpoint` exists in this tree |
| 31 neighbouring modules: `test_human_work_unit`, `test_stop_rules`, `test_run_progress`, the three `test_prerun_*`, `test_progress_events`, `test_driver_event_registry_covers_emitters`, the six `test_lint_plan_*`, the four `test_gate_eval*`, the four `test_arm_eval*`, the three `test_lint_closing*`, `test_scaffold_data_in_sync`, `test_skills_vendored_in_sync`, `test_scaffold_docs`, `test_scaffold_doc_hygiene`, `test_herdr`, `test_eta` | exit 0, `Ran 442 tests`, `OK` |
| the 26 per-criterion oracles in `GATE-01-CRITERIA.md` | all exit 0; none reports `skipped=` |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid"; five warnings (four `produces_driver_helper` empty on T01 to T04, and 33 criteria above the 20 a gate should carry) |
| `python3 -m specfuse.loop.changelog_fragments check` after the seven entries below | exit 0 |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-26 20:04 (`GATE-01.md` `broad_run`, `events.jsonl`)
reports `ok: true` with no failing gate. The 19:36 broad run before it failed (`tests` with 3
failures, `coverage` with no gate marker); commit `d88b160c` fixed it and the re-run came back
clean.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, parking and resuming on time | `ParkOnTimeTest`, `ResumeOnTimeTest` (`tests/test_unit_waits.py`) | yes. A future `not_before` parks the unit `waiting` with `waiting_since`, nothing is dispatched for it or its dependent, an independent unit runs in the same run, and a later clock (including exactly `not_before`) returns it to `pending` and dispatches it. Gap: that `waiting_since` is written once is not asserted across a re-park (follow-up 1). |
| 2, named checks | `CheckSatisfiesTest`, `CheckCadenceTest`, `CheckResolutionTest` (`tests/test_unit_waits.py`) | yes. The configured command runs from the repository root with its `timeout_seconds` (300 default); exit 0 satisfies, another exit or a timeout does not; `every` (15 default) and `not_before` gate the runs; an unknown name blocks the unit and the message names it; a unit's own text never reaches the runner. |
| 3, sleep or exit | `SleepWithinLimitTest`, `ExitBeyondLimitTest`, `WaitingStopTest` (`tests/test_unit_waits.py`) | yes. A tick 20 minutes ahead sleeps once and dispatches; 3 hours ahead, or `--wait-limit 0`, returns 4 without sleeping; a runnable unit goes first; a human block beside a wait is not a waiting stop. Gaps: `main()`'s `--wait-limit` wiring and default are not tested (follow-up 3); the sleeper's argument is checked only through a fake clock, so a wrong argument hangs instead of failing (follow-up 7). |
| 4, giving up | `GiveUpTest` (`tests/test_unit_waits.py`) | yes. Older than 7 days gives up, younger does not, a configured `2h` is honoured, a re-arm starts a fresh clock, the brief names the check and its last exit, the run returns 1. Gap: the 7-day default is bracketed only between 6 and 8 days (follow-up 2). |
| 5, deciders | `TestStopRulesWaiting`, `TestDescribeStrandedWaiting`, `TestSetWuWaiting`, `TestGateEvalWaiting`, `TestArmEvalWaiting`, `TestLintClosingWaiting` (`tests/test_unit_waits_deciders.py`) | yes. Each site has a test with a `waiting` unit: `next_stop` returns kind `waiting` (rc 4), `blocked_stop` does not report it, the stranded explanation names it, `gate_eval` does not count it as an escalation and does not call it passed, `arm_eval` counts it as remaining work, `lint_closing` does not treat it as finished. |
| 6, reporting | `StatusFileTest`, `EventsTest`, `ProgressHookTest`, `EtaAndHerdrTest`, `RunnerOutputTest`, `StatusFileDocTest` (`tests/test_unit_waits_reporting.py`) | yes. STATUS.json carries `status: waiting`, `waits_on`, `resume_at`, `halt_at.kind` and `stop_reason` `waiting`; the three events are emitted, in the schema and in `progress_events.EVENTS`, and forwarded; `eta` and `herdr` take the new kind (Herdr reads it as `idle`). Gaps: the `wait_check_ran` `duration_seconds` and the hook's message wording are not asserted (follow-ups 4 and 5). |
| 7, lint and docs | `WaitsRulesTest`, `WaitChecksTest`, `RegressionTest` (`tests/test_lint_unit_waits.py`); `TestUnitWaitsDocs` (`tests/test_unit_waits_docs.py`) | yes. Every sentence of the clause has a rejecting case that names the key, a well-formed block and `status: waiting` lint clean, the health-endpoint fixture and this repo's `verification.yml` lint clean, and the docs and three skills mention `waiting`. Gap: a quoted `every: "0"` is not tested (follow-up 6). |

### Mutation probe

One text substitution each in a copy of the tree, then the five unit-waits modules with `-b -f`.
The unmodified copy was green first, and a no-op replacement ("control") survived, as it must. 79
substitutions ran: 67 were caught by a failing test, one only by a hang, and 11 survived. The table
lists every one that survived or hung, and counts the rest.

| Substitution | Result |
|---|---|
| 67 substitutions across the seven clauses (dependencies not checked before parking; boundary `>=` made `>`; the wait never returning to `pending`; a unit never set `waiting`; both defaults of 300 s and 15 min; the cadence, the exit-code test, the timeout, the working directory, the check starting before `not_before`, the unknown-name block and its message, the command taken from the unit, `timeout_seconds` and `every` ignored; sleeping past the limit; the default limit 60m to 30m; return code 4 to 5; give-up inverted, the brief losing the exit, the time or the check name, a configured `give_up_after` ignored, the give-up halt returning 0, the unit not set `blocked_human`; `needs_person` true, the stop's rc 1, `blocked_stop` reporting waiting units, the stranded explanation, `lint_closing`, `arm_eval` and `gate_eval` treating `waiting` as finished; `halt_at.kind`, `stop_reason`, `resume_at`, `waits_on`, Herdr, `eta`, the event's `exit_code` and `output_tail`, `unit_wait_satisfied` and `unit_waiting` never emitted, the schema entry, the hook's event list, the status doc; every lint rule of clause 7 and the four forbidden types; a skill or doc losing `waiting` or `give_up_after`) | caught |
| `waiting_since` rewritten each time a unit is parked | **survives (gap, follow-up 1)**; the clause does not say "written once" (`PLAN.md` decision 5 does), so it is not a clause gap |
| `WAIT_GIVE_UP_DEFAULT` `7d` changed to `6d` | **survives (gap, follow-up 2)**; clause 4 names the default `7d` |
| `main()` no longer passes `wait_limit_seconds` to `run()` | **survives (gap, follow-up 3)** |
| the `--wait-limit` CLI default changed to `0` | **survives (gap, follow-up 3)** |
| the sleeper called with `0` instead of the delay | caught only by non-termination: the run loops forever and the probe was killed after about 9 minutes; no assertion failed (follow-up 7) |
| `wait_check_ran`'s `duration_seconds` forced to `0` | **survives (gap, follow-up 4)** |
| the hook's `unit_waiting` message changed to "blocked: person needed" | **survives (gap, follow-up 5)** |
| a quoted `every: "0"` accepted by lint | **survives (gap, follow-up 6)** |
| the `wait_limit_seconds > 0` guard removed | survives; equivalent, because a tick ahead of now always has a delay above 0, so with a limit of 0 the `<=` test still refuses; not a gap |
| unknown `waits:` key no longer reported | survives; clause 7 does not list it, so not a gap |
| the not-ISO error's wording changed (rule kept) | survives; the clause asks for a finding that names the key, and the key stays in the text; not a gap |
| the verification skill's `wait_checks:` heading renamed | survives; the probe was incomplete, as the body still contains the string the test looks for; not a gap |
| two probes whose anchor matched more than once (the give-up halt's return value, the skill's `waiting`) | re-run with a unique anchor or on every occurrence, and caught |

For the follow-up 1 to 6 rows the unmodified code is correct: read directly, `apply_waits` writes
`waiting_since` only when empty, the constants are `7d` and `60m`, `main()` passes the parsed limit,
`wait_check_ran` carries a measured duration, the hook says "no person needed", and the lint
accepts `every` as an int or a digit string at least 1.

## What the loop did NOT verify

- A real wait over wall-clock time. Every test injects the clock and the sleeper (`_now`,
  `_wait_sleep`); none waits for a `not_before` to pass, sleeps for real, or leaves a run parked
  overnight and resumes it with a second process. `_run_wait_check` was run for real in
  `test_default_runner_reports_the_exit_code_and_the_timeout`, but only with `true`, `false`
  and a 0.2-second timeout on `sleep 5`. That the driver keeps a long sleep alive under a real agent
  runner, and that `max_minutes` (decision 9 of `PLAN.md`) bounds it, was not observed.
- A coordinator (Herdr) reading the new fields. `EtaAndHerdrTest` asserts what the driver reports
  (`idle`, not `blocked`); none starts Herdr or reads STATUS.json through it. The `PLAN.md` post-merge
  checklist is the check: on the consumer from the hub handoff, the infra unit split into a human
  "release" unit and a waiting "soak, collect the evidence" unit should show `waiting` with a resume
  time and resume without anyone re-arming it. It cannot be observed before merge and was not run.
- The give-up path against a real operator: the brief is asserted, not read by a person, and the
  re-arm through `/unblock-wu` that its text recommends was not exercised end to end.
- The Windows branch of the check runner (`bash -c` through `resolve_bash`, `taskkill`); every test
  ran on macOS.
- A wait check that forks background children, or whose output is large: the process group is
  killed on a timeout, and the output tail is bounded, but no test starts either.
- `waits:` under the parallel batch path and under `--dry-run`: `apply_waits` skips checks and events
  on a dry run by construction, and the batch path was read, not tested with a waiting unit.
- That the "red" half of each "red first" criterion held (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All added; one changelog entry each in `changelog.d/`, tracing to `FEAT-LOOP-2026-0263`.

1. The `waits:` block in unit front matter: `not_before`, `check`, `every` (default 15 minutes),
   `give_up_after` (default `7d`) (added).
2. The `wait_checks:` list in `.specfuse/verification.yml`: `name`, `command`, `timeout_seconds`
   (default 300) (added).
3. The `waiting` unit status, with `waiting_since`, `wait_checked_at` and `wait_check_exit` on the
   unit (added).
4. Return code 4 of `specfuse run`, and the `--wait-limit` flag (default `60m`, `0` never sleeps)
   (added).
5. STATUS.json: `waits_on` and `resume_at` on a waiting unit in `plan`, `halt_at.kind` `waiting`,
   `stop_reason` `waiting`; Herdr reads that stop reason as `idle` (added).
6. The driver events `unit_waiting`, `wait_check_ran` and `unit_wait_satisfied`, registered in
   `driver-event.schema.json` and forwarded by the progress hook; a give-up halt emits the existing
   `human_escalation` with the new reason `wait_gave_up` (added).
7. Plan lint's findings for `waits:` and `wait_checks:`, and `waiting` accepted as a unit status
   (added).

**Upgrade effect to read before release.** A feature with no `waits:` behaves as before
(`test_feature_without_waits_runs_as_before`, and the neighbouring modules above pass unchanged). A
consumer whose tooling treats any non-zero exit of `specfuse run` as a person being needed will see
return code 4 from a run that only waits; the status file says so (`stop_reason: waiting`).

No separate acknowledgment of this final list is recorded.

## Cost analysis

The seven producing units cost $4.69 against $40.00 planned for them; the feature's plan total is
$45.00 (`planned_cost_usd` in `PLAN.md`) and the gate's `cost_budget_usd` is $55.00. All seven units
passed on attempt 1, so no re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $7.00 | $0.7649 | 1 |
| T02 | $6.00 | $0.5853 | 1 |
| T03 | $6.00 | $0.6598 | 1 |
| T04 | $6.00 | $0.6704 | 1 |
| T05 | $6.00 | $1.3661 | 1 |
| T06 | $5.00 | $0.3836 | 1 |
| T07 | $4.00 | $0.2642 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the seven units | $40.00 | $4.6944 | |

- Spend is 12% of the seven units' plan, 10% of the feature's and 9% of the gate budget. The plan
  over-allocated. The arm predicate's projection of $9.69 (`arm_predicate_evaluated`, 19:36) was
  closer than the $45.00 total, and its $90.00 cap was not near. T05 cost the most ($1.37), as it
  touched the most surfaces (progress, events, schema, eta, herdr, docs).
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work this session did (reading the change, 79 probe
  runs, 26 oracle runs, seven changelog entries) is moderate; the figure is not measured.
- What `events.jsonl` does not price: the two broad runs (19:36 failed, 20:04 clean, the `tests`
  gate taking 1,367 s of the second) and the `d88b160c` fix between them were driver and operator
  work, and `events.jsonl` shows no `cost_usd` for them.
- Off-plan signal: one broad-run failure (`broad_run_gate_failure`, 19:36: `tests` with 3 failures
  and `coverage` with no gate marker, fixed in `tests/test_loop_orchestration.py` by `d88b160c`) and
  one `judge_editing_terminal` escalation (20:04, acknowledged by the operator in the close unit's
  `judge_edit_acknowledged` before this close dispatched). The second was predicted in `PLAN.md`
  decision 11. No unit blocked and no `replan` event was emitted.
