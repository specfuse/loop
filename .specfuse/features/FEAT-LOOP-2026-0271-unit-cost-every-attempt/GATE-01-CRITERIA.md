### T01#1

- **criterion:** Red first: `tests/test_unit_cost_oracle.py::DeadProcessCostRecoveredTest::test_dead_attempt_counts_in_task_completed`
- **oracle:** python3 -m unittest tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py

### T01#2

- **criterion:** `DeadProcessCostRecoveredTest` (clause 1): the fixture has a dead $0.72 attempt and then a $1.03
- **oracle:** python3 -m unittest tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py

### T01#3

- **criterion:** `tests/test_cost_tracking.py::TestCostTrackingIntegration::test_cost_sums_every_attempt_when_the_unit_passes`
- **oracle:** python3 -m unittest tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py

### T01#4

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **oracle:** python3 -m unittest tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py

### T02#1

- **criterion:** Red first: `tests/test_unit_cost_settled.py::MarkerAbsentRuleTest::test_rearmed_unit_recovers_only_after_re_arm_dispatched`
- **oracle:** python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_unit_cost_settled.py

### T02#2

- **criterion:** `MarkerAbsentRuleTest`: attempts before the latest `task_completed` or `re_arm_dispatched` are not
- **oracle:** python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_unit_cost_settled.py

### T02#3

- **criterion:** `RecoveryIsIdempotentTest` (in `tests/test_unit_cost_oracle.py`, un-skipped; clause 2): in
- **oracle:** python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_unit_cost_settled.py

### T02#4

- **criterion:** `InFlightWriteCarriedTest` (new, in `tests/test_unit_cost_settled.py`): a committed cost and
- **oracle:** python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_unit_cost_settled.py

### T02#5

- **criterion:** The test in criterion 1 passes, `RecoveryIsIdempotentTest` passes, and so do the `runs_tests:`
- **oracle:** python3 -m unittest tests.test_unit_cost_settled tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_unit_cost_settled.py

### T03#1

- **criterion:** Red first: `tests/test_usage_partial.py::UsagePartialReasonTest::test_non_json_session_output_marks_no_envelope`
- **oracle:** python3 -m unittest tests.test_usage_partial tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/events_stats.py, tests/test_unit_cost_oracle.py, tests/test_usage_partial.py

### T03#2

- **criterion:** `UsagePartialReasonTest`: each reason fires on its input. It does not fire on a complete envelope,
- **oracle:** python3 -m unittest tests.test_usage_partial tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/events_stats.py, tests/test_unit_cost_oracle.py, tests/test_usage_partial.py

### T03#3

- **criterion:** `tests/test_usage_partial.py::EventsStatsCostUnreadTest`: a passed `no_envelope` attempt is left out
- **oracle:** python3 -m unittest tests.test_usage_partial tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/events_stats.py, tests/test_unit_cost_oracle.py, tests/test_usage_partial.py

### T03#4

- **criterion:** The test in criterion 1 passes, `PartialUsageMarkedTest` passes, and so do the `runs_tests:`
- **oracle:** python3 -m unittest tests.test_usage_partial tests.test_unit_cost_oracle tests.test_cost_tracking -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/events_stats.py, tests/test_unit_cost_oracle.py, tests/test_usage_partial.py

### T04#1

- **criterion:** Red first: `tests/test_close_recorded_cost.py::RecordedCostSectionTest::test_close_prompt_names_partial_attempt`
- **oracle:** python3 -m unittest tests.test_close_recorded_cost tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_close_recorded_cost.py

### T04#2

- **criterion:** `RecordedCostSectionTest`: the fixture gate has one unit with a recovered dead attempt and one with a
- **oracle:** python3 -m unittest tests.test_close_recorded_cost tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_close_recorded_cost.py

### T04#3

- **criterion:** `CloseToldRecordedCostTest` (in `tests/test_unit_cost_oracle.py`, un-skipped): a terminal close
- **oracle:** python3 -m unittest tests.test_close_recorded_cost tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_close_recorded_cost.py

### T04#4

- **criterion:** The test in criterion 1 passes, `CloseToldRecordedCostTest` passes, and so do the `runs_tests:`
- **oracle:** python3 -m unittest tests.test_close_recorded_cost tests.test_unit_cost_oracle -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** specfuse/loop/cost.py, specfuse/loop/loop.py, tests/test_unit_cost_oracle.py, tests/test_close_recorded_cost.py

### T05#1

- **criterion:** Red first: `tests/test_unit_cost_docs.py::UnitCostDocsTest::test_methodology_names_usage_partial_and_settled_marker`
- **oracle:** python3 -m unittest tests.test_unit_cost_docs -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, tests/test_unit_cost_docs.py

### T05#2

- **criterion:** `UnitCostDocsTest`: `docs/methodology.md` names `cost_settled_through`, `usage_partial`, each of
- **oracle:** python3 -m unittest tests.test_unit_cost_docs -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, tests/test_unit_cost_docs.py

### T05#3

- **criterion:** The test in criterion 1 passes, and so do the `runs_tests:` modules.
- **oracle:** python3 -m unittest tests.test_unit_cost_docs -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `06eb514a`
- **attempt:** `1`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, .specfuse/rules/close-discipline.md, specfuse/loop/data/rules/close-discipline.md, .specfuse/templates/WU.template.md, specfuse/loop/data/templates/WU.template.md, tests/test_unit_cost_docs.py
