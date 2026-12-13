### T01#1

- **criterion:** Red first: `tests/test_heartbeat_outcome.py` (new) is written before the adapter change, and
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#2

- **criterion:** `NoOutcomeValuesTest`: rows with none of the four values give exactly today's findings for
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#3

- **criterion:** `FailingScheduleTest`: `consecutiveFailures: "2"` on a target with no
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#4

- **criterion:** A failing and a silent target on the same component yield findings with different
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#5

- **criterion:** The query test asserts one query, `arg_max(TimeGenerated, Properties)`, `first_heartbeat`
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T01#6

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome -b` passes, and so do the existing
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py, tests/test_app_insights_query_schema_check.py

### T02#1

- **criterion:** Red first: `StuckTickTest`, `NoRecentSuccessTest` and `OutcomeContextTest` are added to
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#2

- **criterion:** `StuckTickTest`, on an hourly cron: `lastStartedAt` 10:00, `lastFinishedAt` 09:05, event at
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#3

- **criterion:** `NoRecentSuccessTest`: with no `success_within`, an old `lastSucceededAt` files nothing;
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#4

- **criterion:** The three outcome classes and `silent-schedule` on one target, and a failing and a silent
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#5

- **criterion:** `OutcomeContextTest`: each outcome finding's context carries the four values as received
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome -b` passes, with the other modules named in
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_heartbeat_outcome.py

### T03#1

- **criterion:** Red first: `IngestionLagTest` in `tests/test_heartbeat_outcome.py` and
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#2

- **criterion:** `IngestionLagTest`: a target declaring `ingestion_lag: 1m` with a missed firing 61 seconds
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#3

- **criterion:** Lint: `ingestion_lag: soon`, `success_within: 1 day` and `max_consecutive_failures` of `-1`,
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T03#4

- **criterion:** `python3 -m unittest tests.test_heartbeat_outcome tests.test_lint_monitoring_heartbeat_keys -b`
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/loop/lint_monitoring.py, tests/test_heartbeat_outcome.py, tests/test_lint_monitoring_heartbeat_keys.py

### T04#1

- **criterion:** Red first: a new test in `tests/test_heartbeat_emission_contract.py` asserting that each of the
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#2

- **criterion:** The rule (both copies) says: the four values may be carried on `ScheduleHeartbeat`; each is
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#3

- **criterion:** `monitoring-schema.md` (both copies): the `heartbeat` target row lists `ingestion_lag`,
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#4

- **criterion:** `monitoring.yml.example` (both copies) shows one heartbeat target using the new keys, and
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T04#5

- **criterion:** The contract test and the scaffold-data sync test pass:
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_heartbeat_emission_contract.py

### T05#1

- **criterion:** On this feature's branch, with the class's environment set, run
- **state:** `unverified`

### T05#2

- **criterion:** If the heartbeat query fails, record the error in `evidence` and leave this unit blocked: the
- **state:** `unverified`
