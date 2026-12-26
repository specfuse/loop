### T01#1

- **criterion:** Red first: `tests/test_memory_regression.py` (new) fails on HEAD. Classes include
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_memory_regression.py, tests/test_app_insights_query_schema_check.py

### T01#2

- **criterion:** `DispatchTest`: the monitor CLI resolves `memory-regression` to `MemoryRegressionAdapter` for the
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_memory_regression.py, tests/test_app_insights_query_schema_check.py

### T01#3

- **criterion:** `RegressionFiresTest`: a previous version whose pods measure 300 MiB at `at_age` and a new
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_memory_regression.py, tests/test_app_insights_query_schema_check.py

### T01#4

- **criterion:** `ArtifactShapeTest`: `check_type` and `failure_class` are `memory-regression`; the signature
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_memory_regression.py, tests/test_app_insights_query_schema_check.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_memory_regression -b` passes, and so do, by name:
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/providers/azure_app_insights.py, tests/test_memory_regression.py, tests/test_app_insights_query_schema_check.py

### T02#1

- **criterion:** Red first: new classes in `tests/test_memory_regression.py` fail on HEAD: `EqualAgeTest`,
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T02#2

- **criterion:** `EqualAgeTest`: a pod's value is the median of its samples in
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T02#3

- **criterion:** `ReleaseSelectionTest`: a new version whose first sighting plus `window_after_deploy` is after
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T02#4

- **criterion:** `ThresholdTest`: exactly `ratio` × and exactly `min_delta` more fires; just under either does
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T02#5

- **criterion:** `NoMatchingPodTest`: query rows with versions but no joined pod yield no finding and one skip
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_memory_regression -b` passes, and so do `tests.test_monitor_cli`,
- **state:** `unverified`
- **covers:** specfuse/monitor/providers/azure_app_insights.py, specfuse/monitor/cli.py, tests/test_memory_regression.py

### T03#1

- **criterion:** Red first: `tests/test_lint_monitoring_memory_regression.py` (new) fails on HEAD.
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_memory_regression.py

### T03#2

- **criterion:** Each rule in `GATE-01.md` clause 5's lint sentence has a rejecting case whose finding names the
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_memory_regression.py

### T03#3

- **criterion:** Regression on an existing valid fixture: the repo's `.specfuse/monitoring.yml.example` and an
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_memory_regression.py

### T03#4

- **criterion:** The schema doc and its packaged copy are identical after the sync script and document the check
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_memory_regression.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_lint_monitoring_memory_regression tests.test_lint_monitoring
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, tests/test_lint_monitoring_memory_regression.py

### T04#1

- **criterion:** On this feature's branch, with the class's environment set to such a workspace, run
- **state:** `unverified`

### T04#2

- **criterion:** If it fails, record the error in `evidence` and leave this unit blocked: the query goes back to
- **state:** `unverified`
