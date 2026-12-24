### T01#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap.py` (new; classes `CapHoldsTest`,
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py

### T01#2

- **criterion:** `CapHoldsTest` (clause 1): 25 new fingerprints and no `issue_cap` give 10 finding creates and
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py

### T01#3

- **criterion:** `ReportedAndNonZeroTest` (clause 2): the summary line, exit code 1 and the rewritten
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py

### T02#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap_summary.py` (new; classes
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T02#2

- **criterion:** `SummaryUpdatedTest` (clause 3): a second run with the same 15 overflow fingerprints makes one
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_summary -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T02#3

- **criterion:** `HeldWhileOpenTest` and `ReleasedWhenClosedTest` (clause 4): a held fingerprint under the cap
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_summary -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T02#4

- **criterion:** `OwnIssueWinsTest` (clause 4): a fingerprint with an existing issue past the cap is updated
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_summary -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T02#5

- **criterion:** `SummaryErrorHoldsWatermarkTest` (clause 5): each of a failing listing, create and edit is
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_summary -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T03#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap_config.py` (new; classes `IssueCapLintTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py

### T03#2

- **criterion:** `IssueCapLintTest`: `issue_cap: 5` gives no finding; `0`, `-1`, `true`, `2.5` and `"10"` each
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_config -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py

### T03#3

- **criterion:** `DryRunReportsCapTest`: a dry run with 25 findings and the default cap prints, for the
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_config -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py

### T03#4

- **criterion:** `DocumentedTest`: both example files carry the same commented `issue_cap` line, and the
- **oracle:** python3 -m unittest tests.test_monitor_issue_cap_config -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py

### T03#5

- **criterion:** The packaged copy is produced by `bash scripts/sync-scaffold.sh` (it lists
- **oracle:** diff .specfuse/monitoring.yml.example specfuse/loop/data/monitoring.yml.example
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b5f6b268`
- **attempt:** `1`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py
