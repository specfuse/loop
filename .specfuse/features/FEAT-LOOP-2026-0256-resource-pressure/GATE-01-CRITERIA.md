### T01#1

- **criterion:** Red first: `tests/test_resource_pressure.py` (new) fails on HEAD. Classes include
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/artifact.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T01#2

- **criterion:** `DispatchTest`: the monitor CLI resolves `resource-pressure` to `ResourcePressureAdapter` for the
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/artifact.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T01#3

- **criterion:** `OomKilledTest`: rows with `ContainerLastStatus.reason == "OOMKilled"` and `finishedAt` 10 minutes
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/artifact.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T01#4

- **criterion:** `ArtifactShapeTest`: the finding's `failure_class` is `oom-killed`, its signature
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/artifact.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
- **oracle:** python3 -m unittest tests.test_resource_pressure tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_app_insights_adapters tests.test_monitor_cli tests.test_lint_monitoring tests.test_backlog_stalled_adapter tests.test_heartbeat_adapter -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/artifact.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T02#1

- **criterion:** Red first: new classes `MemoryNearLimitTest`, `RestartLoopTest` and `ThresholdOverrideTest` in
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T02#2

- **criterion:** `MemoryNearLimitTest`: samples at 0.90 × limit for the whole 30 minutes file one
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T02#3

- **criterion:** `RestartLoopTest`: restart count rising 2 → 5 within `window` files one `restart-loop` with the
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T02#4

- **criterion:** `ThresholdOverrideTest`: a check-level `memory_ratio: 0.95` stops the 0.90 case; a target-level
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
- **oracle:** python3 -m unittest tests.test_resource_pressure tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_app_insights_adapters tests.test_monitor_cli tests.test_lint_monitoring tests.test_backlog_stalled_adapter tests.test_heartbeat_adapter -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py, tests/test_app_insights_query_schema_check.py

### T03#1

- **criterion:** Red first: `tests/test_lint_monitoring_resource_pressure.py` (new) fails on HEAD.
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_resource_pressure.py

### T03#2

- **criterion:** A `resource-pressure` check without `targets`, a target without `namespace` or `name`, `window:
- **oracle:** python3 -m unittest tests.test_lint_monitoring_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_resource_pressure.py

### T03#3

- **criterion:** The schema doc (both copies) names `resource-pressure`, the three failure classes and the four
- **oracle:** python3 -m unittest tests.test_monitoring_example tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_resource_pressure.py, tests/test_monitoring_example.py

### T03#4

- **criterion:** `python3 -m unittest tests.test_lint_monitoring_resource_pressure tests.test_resource_pressure -b`
- **oracle:** python3 -m unittest tests.test_lint_monitoring_resource_pressure tests.test_resource_pressure tests.test_lint_monitoring tests.test_lint_monitoring_heartbeat_keys tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_resource_pressure.py

### T04#1

- **criterion:** Red first: `tests/test_runtime_metrics_rule.py` (new) fails on HEAD; it asserts the section
- **state:** `unverified`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, tests/test_runtime_metrics_rule.py

### T04#2

- **criterion:** Both copies are identical (`tests.test_scaffold_data_in_sync` passes).
- **oracle:** python3 -m unittest tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, tests/test_runtime_metrics_rule.py, tests/test_scaffold_data_in_sync.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_runtime_metrics_rule tests.test_scaffold_data_in_sync -b` passes,
- **oracle:** python3 -m unittest tests.test_runtime_metrics_rule tests.test_scaffold_data_in_sync tests.test_heartbeat_emission_contract -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** .specfuse/rules/design-for-diagnosis.md, specfuse/loop/data/rules/design-for-diagnosis.md, tests/test_runtime_metrics_rule.py

### T06#1

- **criterion:** Red first: a new class `DeploymentTargetTest` in `tests/test_resource_pressure.py` fails on HEAD.
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py

### T06#2

- **criterion:** `DeploymentTargetTest`: with target `{namespace: prod, name: api}`, an OOM row with
- **oracle:** python3 -m unittest tests.test_resource_pressure -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py

### T06#3

- **criterion:** `python3 -m unittest tests.test_resource_pressure -b` passes, and so do, by name:
- **oracle:** python3 -m unittest tests.test_resource_pressure tests.test_app_insights_query_schema_check tests.test_app_insights_workspace_schema tests.test_app_insights_adapters tests.test_monitor_cli tests.test_lint_monitoring tests.test_backlog_stalled_adapter tests.test_heartbeat_adapter -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `8d39480a`
- **attempt:** `1`
- **carried_from_attempt:** `1`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, tests/test_resource_pressure.py

### T05#1

- **criterion:** On this feature's branch, with the class's environment set to a workspace that has Container
- **oracle:** read `work/FEAT-LOOP-2026-0256_T05/live-run.txt` (operator-recorded; not re-run here)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `6b6f2214`
- **attempt:** `1`

### T05#2

- **criterion:** If it fails, record the error in `evidence` and leave this unit blocked: the query goes back to
- **state:** `unverified`
