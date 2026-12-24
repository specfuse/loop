### T01#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap.py` (new; classes `CapHoldsTest`,
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py

### T01#2

- **criterion:** `CapHoldsTest` (clause 1): 25 new fingerprints and no `issue_cap` give 10 finding creates and
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py
- **invalidated_by:** specfuse/monitor/cli.py

### T01#3

- **criterion:** `ReportedAndNonZeroTest` (clause 2): the summary line, exit code 1 and the rewritten
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap.py
- **invalidated_by:** specfuse/monitor/cli.py

### T02#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap_summary.py` (new; classes
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py

### T02#2

- **criterion:** `SummaryUpdatedTest` (clause 3): a second run with the same 15 overflow fingerprints makes one
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py
- **invalidated_by:** specfuse/monitor/cli.py

### T02#3

- **criterion:** `HeldWhileOpenTest` and `ReleasedWhenClosedTest` (clause 4): a held fingerprint under the cap
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py
- **invalidated_by:** specfuse/monitor/cli.py

### T02#4

- **criterion:** `OwnIssueWinsTest` (clause 4): a fingerprint with an existing issue past the cap is updated
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py
- **invalidated_by:** specfuse/monitor/cli.py

### T02#5

- **criterion:** `SummaryErrorHoldsWatermarkTest` (clause 5): each of a failing listing, create and edit is
- **state:** `unverified`
- **covers:** specfuse/monitor/cli.py, specfuse/monitor/issues.py, tests/test_monitor_issue_cap_summary.py
- **invalidated_by:** specfuse/monitor/cli.py

### T03#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap_config.py` (new; classes `IssueCapLintTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py

### T03#2

- **criterion:** `IssueCapLintTest`: `issue_cap: 5` gives no finding; `0`, `-1`, `true`, `2.5` and `"10"` each
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py
- **invalidated_by:** specfuse/monitor/cli.py

### T03#3

- **criterion:** `DryRunReportsCapTest`: a dry run with 25 findings and the default cap prints, for the
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py
- **invalidated_by:** specfuse/monitor/cli.py

### T03#4

- **criterion:** `DocumentedTest`: both example files carry the same commented `issue_cap` line, and the
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py
- **invalidated_by:** specfuse/monitor/cli.py

### T03#5

- **criterion:** The packaged copy is produced by `bash scripts/sync-scaffold.sh` (it lists
- **state:** `unverified`
- **covers:** specfuse/loop/lint_monitoring.py, specfuse/monitor/cli.py, .specfuse/monitoring.yml.example, specfuse/loop/data/monitoring.yml.example, docs/concepts/monitoring-schema.md, tests/test_monitor_issue_cap_config.py
- **invalidated_by:** specfuse/monitor/cli.py

### T04#1

- **criterion:** Red, then green: `tests/test_monitor_issue_cap_pages.py` (new; classes
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, tests/test_monitor_issue_cap_pages.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md

### T04#2

- **criterion:** `LargeOverflowFitsTest`: one component, 410 new fingerprints, default cap. The run creates 10
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, tests/test_monitor_issue_cap_pages.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md

### T04#3

- **criterion:** `PagesUpdatedTest`: a second run seeing the same 400 overflow fingerprints, with the first
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, tests/test_monitor_issue_cap_pages.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md

### T04#4

- **criterion:** `ClosedPageReleasesOnlyItsOwnTest`: with page 1 absent from the open listing, a fingerprint
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, tests/test_monitor_issue_cap_pages.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md

### T04#5

- **criterion:** `docs/concepts/monitoring-schema.md` says a component's summary continues on further pages
- **state:** `unverified`
- **covers:** specfuse/monitor/issues.py, specfuse/monitor/cli.py, tests/test_monitor_issue_cap_pages.py, docs/concepts/monitoring-schema.md, specfuse/loop/data/docs/concepts/monitoring-schema.md
