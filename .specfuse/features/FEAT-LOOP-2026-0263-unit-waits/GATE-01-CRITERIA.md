### T01#1

- **criterion:** Red first: `tests/test_unit_waits.py` (new) fails on HEAD. Classes include `ParkOnTimeTest` and
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#2

- **criterion:** `ParkOnTimeTest`: in a fixture feature where T01 is done and T02 has `waits.not_before` an hour
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#3

- **criterion:** `ResumeOnTimeTest`: the same fixture with the clock two hours later: T02 goes `waiting` →
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#4

- **criterion:** A feature with no `waits:` anywhere runs exactly as before (the existing human-unit and
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so do `tests.test_human_work_unit`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/stop_rules.py, specfuse/loop/lint_plan.py, tests/test_unit_waits.py

### T02#1

- **criterion:** Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `CheckSatisfiesTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#2

- **criterion:** `CheckSatisfiesTest`: a check whose runner returns 0 satisfies the wait (unit dispatched in the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#3

- **criterion:** `CheckCadenceTest`: a check is not re-run before `wait_checked_at + every` (default 15 minutes);
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#4

- **criterion:** `CheckResolutionTest`: a `check` name absent from `wait_checks:` blocks the unit
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so do the existing `prerun` test
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#1

- **criterion:** Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `SleepWithinLimitTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#2

- **criterion:** `SleepWithinLimitTest`: a tick 20 minutes ahead with the default limit makes the run call the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#3

- **criterion:** `ExitBeyondLimitTest`: a tick 3 hours ahead, or any tick with `--wait-limit 0`, returns 4 without
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#4

- **criterion:** `GiveUpTest`: `waiting_since` older than `give_up_after` (default `7d`; a configured `2h` honoured)
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_unit_waits -b` passes, and so does `tests.test_human_work_unit`.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_unit_waits.py

### T04#1

- **criterion:** Red first: `tests/test_unit_waits_deciders.py` (new) fails on HEAD, one test per site above with a
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#2

- **criterion:** `blocked_stop` does not report a waiting unit as stranded; `next_stop` returns kind `waiting`
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#3

- **criterion:** The stranded-unit explanation names a waiting dependency as waiting, not as unexplained.
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#4

- **criterion:** `gate_eval` does not disable auto-close and `arm_eval` does not arm while a unit waits; a gate
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T04#5

- **criterion:** `python3 -m unittest tests.test_unit_waits_deciders tests.test_unit_waits tests.test_stop_rules
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_unit_waits_deciders.py

### T05#1

- **criterion:** Red first: `tests/test_unit_waits_reporting.py` (new) fails on HEAD.
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#2

- **criterion:** After a run that parks a unit, STATUS.json shows that unit with `status: waiting`, `waits_on`
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#3

- **criterion:** `unit_waiting`, `wait_check_ran` (exit code, duration, output tail) and `unit_wait_satisfied` are
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#4

- **criterion:** `eta` and `herdr` accept the new kind and reason without error; Herdr does not report a waiting
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#5

- **criterion:** `docs/status-file.md` and its packaged copy document the status, the fields, the kind, the stop
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T05#6

- **criterion:** `python3 -m unittest tests.test_unit_waits_reporting tests.test_unit_waits tests.test_run_progress
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/progress_events.py, specfuse/loop/eta.py, specfuse/loop/herdr.py, specfuse/loop/loop.py, specfuse/loop/data/schemas/driver-event.schema.json, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_unit_waits_reporting.py

### T06#1

- **criterion:** Red first: `tests/test_lint_unit_waits.py` (new) fails on HEAD.
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#2

- **criterion:** A rejecting case, with a finding naming the key, for each rule in `GATE-01.md` clause 7's lint
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#3

- **criterion:** Regression on an existing valid fixture: `FEAT-LOOP-2026-0001-health-endpoint` and this repo's
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T06#4

- **criterion:** `python3 -m unittest tests.test_lint_unit_waits tests.test_unit_waits -b` passes, and so do the
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, tests/test_lint_unit_waits.py

### T07#1

- **criterion:** Red first: `tests/test_unit_waits_docs.py` (new) fails on HEAD; it asserts that the author docs
- **state:** `unverified`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md

### T07#2

- **criterion:** Canonical and packaged copies are identical after the sync scripts.
- **state:** `unverified`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md

### T07#3

- **criterion:** `python3 -m unittest tests.test_unit_waits_docs -b` passes, and so do the scaffold and skills
- **state:** `unverified`
- **covers:** tests/test_unit_waits_docs.py, docs/methodology.md, .specfuse/templates/WU.template.md, plugins/specfuse/skills/verification/SKILL.md, plugins/specfuse/skills/authoring-work-units/SKILL.md, plugins/specfuse/skills/unblock-wu/SKILL.md, plugins/specfuse/skills/attention/SKILL.md, plugins/specfuse/skills/gate-status/SKILL.md, specfuse/loop/data/docs/methodology.md, specfuse/loop/data/templates/WU.template.md
