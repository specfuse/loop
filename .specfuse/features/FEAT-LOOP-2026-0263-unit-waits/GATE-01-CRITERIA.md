### T01#1

- **criterion:** Red first: `tests/test_unit_waits.py` (new) fails on HEAD. Classes include `ParkOnTimeTest` and
- **oracle:** python3 -m unittest -b tests.test_unit_waits.ParkOnTimeTest tests.test_unit_waits.ResumeOnTimeTest
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#2

- **criterion:** `ParkOnTimeTest`: in a fixture feature where T01 is done and T02 has `waits.not_before` an hour
- **oracle:** python3 -m unittest -b tests.test_unit_waits.ParkOnTimeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#3

- **criterion:** `ResumeOnTimeTest`: the same fixture with the clock two hours later: T02 goes `waiting` →
- **oracle:** python3 -m unittest -b tests.test_unit_waits.ResumeOnTimeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#4

- **criterion:** A feature with no `waits:` anywhere runs exactly as before (the existing human-unit and
- **oracle:** python3 -m unittest -b tests.test_unit_waits.ParkOnTimeTest.test_feature_without_waits_runs_as_before tests.test_human_work_unit tests.test_stop_rules
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so do `tests.test_human_work_unit`,
- **oracle:** python3 -m unittest -b tests.test_unit_waits tests.test_human_work_unit tests.test_stop_rules tests.test_run_progress
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T02#1

- **criterion:** Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `CheckSatisfiesTest`,
- **oracle:** python3 -m unittest -b tests.test_unit_waits.CheckSatisfiesTest tests.test_unit_waits.CheckCadenceTest tests.test_unit_waits.CheckResolutionTest
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#2

- **criterion:** `CheckSatisfiesTest`: a check whose runner returns 0 satisfies the wait (unit dispatched in the
- **oracle:** python3 -m unittest -b tests.test_unit_waits.CheckSatisfiesTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#3

- **criterion:** `CheckCadenceTest`: a check is not re-run before `wait_checked_at + every` (default 15 minutes);
- **oracle:** python3 -m unittest -b tests.test_unit_waits.CheckCadenceTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#4

- **criterion:** `CheckResolutionTest`: a `check` name absent from `wait_checks:` blocks the unit
- **oracle:** python3 -m unittest -b tests.test_unit_waits.CheckResolutionTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so do the existing `prerun` test
- **oracle:** python3 -m unittest -b tests.test_unit_waits tests.test_prerun_capture tests.test_prerun_oracles tests.test_prerun_wiring tests.test_human_work_unit
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#1

- **criterion:** Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `SleepWithinLimitTest`,
- **oracle:** python3 -m unittest -b tests.test_unit_waits.SleepWithinLimitTest tests.test_unit_waits.ExitBeyondLimitTest tests.test_unit_waits.GiveUpTest
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#2

- **criterion:** `SleepWithinLimitTest`: a tick 20 minutes ahead with the default limit makes the run call the
- **oracle:** python3 -m unittest -b tests.test_unit_waits.SleepWithinLimitTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#3

- **criterion:** `ExitBeyondLimitTest`: a tick 3 hours ahead, or any tick with `--wait-limit 0`, returns 4 without
- **oracle:** python3 -m unittest -b tests.test_unit_waits.ExitBeyondLimitTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#4

- **criterion:** `GiveUpTest`: `waiting_since` older than `give_up_after` (default `7d`; a configured `2h` honoured)
- **oracle:** python3 -m unittest -b tests.test_unit_waits.GiveUpTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so does `tests.test_human_work_unit`.
- **oracle:** python3 -m unittest -b tests.test_unit_waits tests.test_human_work_unit
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T04#1

- **criterion:** Red first: `tests/test_unit_waits_deciders.py` (new) fails on HEAD, one test per site above with a
- **oracle:** python3 -m unittest -b tests.test_unit_waits_deciders
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#2

- **criterion:** `blocked_stop` does not report a waiting unit as stranded; `next_stop` returns kind `waiting`
- **oracle:** python3 -m unittest -b tests.test_unit_waits_deciders.TestStopRulesWaiting tests.test_unit_waits.WaitingStopTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#3

- **criterion:** The stranded-unit explanation names a waiting dependency as waiting, not as unexplained.
- **oracle:** python3 -m unittest -b tests.test_unit_waits_deciders.TestDescribeStrandedWaiting
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#4

- **criterion:** `gate_eval` does not disable auto-close and `arm_eval` does not arm while a unit waits; a gate
- **oracle:** python3 -m unittest -b tests.test_unit_waits_deciders.TestGateEvalWaiting tests.test_unit_waits_deciders.TestArmEvalWaiting tests.test_unit_waits_deciders.TestLintClosingWaiting tests.test_unit_waits_deciders.TestSetWuWaiting
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#5

- **criterion:** `python3 -m unittest tests.test_unit_waits_deciders tests.test_unit_waits tests.test_stop_rules
- **oracle:** python3 -m unittest -b tests.test_unit_waits_deciders tests.test_unit_waits tests.test_stop_rules tests.test_gate_eval tests.test_arm_eval tests.test_lint_closing
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T05#1

- **criterion:** Red first: `tests/test_unit_waits_reporting.py` (new) fails on HEAD.
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#2

- **criterion:** After a run that parks a unit, STATUS.json shows that unit with `status: waiting`, `waits_on`
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting.StatusFileTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#3

- **criterion:** `unit_waiting`, `wait_check_ran` (exit code, duration, output tail) and `unit_wait_satisfied` are
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting.EventsTest tests.test_unit_waits_reporting.ProgressHookTest tests.test_progress_events tests.test_driver_event_registry_covers_emitters
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#4

- **criterion:** `eta` and `herdr` accept the new kind and reason without error; Herdr does not report a waiting
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting.EtaAndHerdrTest tests.test_unit_waits_reporting.RunnerOutputTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#5

- **criterion:** `docs/status-file.md` and its packaged copy document the status, the fields, the kind, the stop
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting.StatusFileDocTest tests.test_scaffold_data_in_sync
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#6

- **criterion:** `python3 -m unittest tests.test_unit_waits_reporting tests.test_unit_waits tests.test_run_progress
- **oracle:** python3 -m unittest -b tests.test_unit_waits_reporting tests.test_unit_waits tests.test_run_progress tests.test_progress_events tests.test_driver_event_registry_covers_emitters
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T06#1

- **criterion:** Red first: `tests/test_lint_unit_waits.py` (new) fails on HEAD.
- **oracle:** python3 -m unittest -b tests.test_lint_unit_waits
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#2

- **criterion:** A rejecting case, with a finding naming the key, for each rule in `GATE-01.md` clause 7's lint
- **oracle:** python3 -m unittest -b tests.test_lint_unit_waits.WaitsRulesTest tests.test_lint_unit_waits.WaitChecksTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#3

- **criterion:** Regression on an existing valid fixture: `FEAT-LOOP-2026-0001-health-endpoint` and this repo's
- **oracle:** python3 -m unittest -b tests.test_lint_unit_waits.RegressionTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#4

- **criterion:** `python3 -m unittest tests.test_lint_unit_waits tests.test_unit_waits -b` passes, and so do the
- **oracle:** python3 -m unittest -b tests.test_lint_unit_waits tests.test_unit_waits tests.test_lint_plan_contract_fields tests.test_lint_plan_errors tests.test_lint_plan_next_draft tests.test_lint_plan_relative_import tests.test_lint_plan_verdict_exempt tests.test_lint_planning_sections
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T07#1

- **criterion:** Red first: `tests/test_unit_waits_docs.py` (new) fails on HEAD; it asserts that the author docs
- **oracle:** python3 -m unittest -b tests.test_unit_waits_docs
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md

### T07#2

- **criterion:** Canonical and packaged copies are identical after the sync scripts.
- **oracle:** python3 -m unittest -b tests.test_unit_waits_docs.TestUnitWaitsDocs.test_packaged_copies_identical tests.test_scaffold_data_in_sync
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md

### T07#3

- **criterion:** `python3 -m unittest tests.test_unit_waits_docs -b` passes, and so do the scaffold and skills
- **oracle:** python3 -m unittest -b tests.test_unit_waits_docs tests.test_scaffold_data_in_sync tests.test_skills_vendored_in_sync tests.test_scaffold_docs tests.test_scaffold_doc_hygiene
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `811da399338708cdcbd64580fdac5e6d47ba0e6b`
- **attempt:** `1`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md
