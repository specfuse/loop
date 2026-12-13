### T01#1

- **criterion:** Red first: `tests/test_heartbeat_outcome.py` (new) is written before the adapter change, and
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#2

- **criterion:** `NoOutcomeValuesTest`: rows with none of the four values give exactly today's findings for
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#3

- **criterion:** `FailingScheduleTest`: `consecutiveFailures: "2"` on a target with no
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#4

- **criterion:** A failing and a silent target on the same component yield findings with different
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#5

- **criterion:** The query test asserts one query, `arg_max(TimeGenerated, Properties)`, `first_heartbeat`
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome tests.test_app_insights_query_schema_check -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#6

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome -b` passes, and so do the existing
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome tests.test_heartbeat_adapter tests.test_heartbeat tests.test_heartbeat_early_firing tests.test_heartbeat_ingestion_lag tests.test_heartbeat_emission_contract tests.test_app_insights_adapters tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_monitor_cli -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T02#1

- **criterion:** Red first: `StuckTickTest`, `NoRecentSuccessTest` and `OutcomeContextTest` are added to
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#2

- **criterion:** `StuckTickTest`, on an hourly cron: `lastStartedAt` 10:00, `lastFinishedAt` 09:05, event at
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#3

- **criterion:** `NoRecentSuccessTest`: with no `success_within`, an old `lastSucceededAt` files nothing;
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#4

- **criterion:** The three outcome classes and `silent-schedule` on one target, and a failing and a silent
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#5

- **criterion:** `OutcomeContextTest`: each outcome finding's context carries the four values as received
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome -b` passes, with the other modules named in
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome tests.test_heartbeat_adapter tests.test_heartbeat tests.test_heartbeat_early_firing tests.test_heartbeat_ingestion_lag tests.test_heartbeat_emission_contract tests.test_app_insights_adapters tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_monitor_cli -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T03#1

- **criterion:** Red first: `IngestionLagTest` in `tests/test_heartbeat_outcome.py` and
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome tests.test_lint_monitoring_heartbeat_keys -b (passing half only)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#2

- **criterion:** `IngestionLagTest`: a target declaring `ingestion_lag: 1m` with a missed firing 61 seconds
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#3

- **criterion:** Lint: `ingestion_lag: soon`, `success_within: 1 day` and `max_consecutive_failures` of `-1`,
- **oracle:** python3 -m unittest tests.test_lint_monitoring_heartbeat_keys -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#4

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome tests.test_lint_monitoring_heartbeat_keys -b`
- **oracle:** python3 -m unittest tests.test_heartbeat_outcome tests.test_lint_monitoring_heartbeat_keys -b plus every tests/test_lint_monitoring*.py module
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T04#1

- **criterion:** Red first: a new test in `tests/test_heartbeat_emission_contract.py` asserting that each of the
- **oracle:** python3 -m unittest tests.test_heartbeat_emission_contract -b (passing half only)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#2

- **criterion:** The rule (both copies) says: the four values may be carried on `ScheduleHeartbeat`; each is
- **oracle:** read of both copies, and diff between them
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#3

- **criterion:** `monitoring-schema.md` (both copies): the `heartbeat` target row lists `ingestion_lag`,
- **oracle:** read of both copies, and diff between them
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#4

- **criterion:** `monitoring.yml.example` (both copies) shows one heartbeat target using the new keys, and
- **oracle:** python3 -m specfuse.loop.lint_monitoring .specfuse/monitoring.yml.example
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#5

- **criterion:** The contract test and the scaffold-data sync test pass:
- **oracle:** python3 -m unittest tests.test_heartbeat_emission_contract tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T05#1

- **criterion:** On this feature's branch, with the class's environment set, run
- **oracle:** T05 frontmatter evidence (human unit; not re-run by the close)
- **kind:** `broad`
- **state:** `pass`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`

### T05#2

- **criterion:** If the heartbeat query fails, record the error in `evidence` and leave this unit blocked: the
- **oracle:** not triggered: T05 reports the query did not fail
- **kind:** `broad`
- **state:** `unverified`
- **proved_at_sha:** `78c9e2b7`
- **attempt:** `1`
