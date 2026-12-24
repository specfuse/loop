---
id: FEAT-LOOP-2026-0260/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/loop/lint_monitoring.py
  - specfuse/monitor/cli.py
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
  - docs/concepts/monitoring-schema.md
  - tests/test_monitor_issue_cap_config.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T13:07:52.925011+00:00
duration_seconds: 38.155
cost_usd: 0.231609
input_tokens: 20
output_tokens: 4891
---

# T03 — `issue_cap` is linted, shown in a dry run, and documented

**Objective.** An operator can set `components[].issue_cap`, gets a lint error for a bad value,
sees the cap's effect in a dry run, and finds the key, the default and the summary issue in the
schema docs and the example config.

**Context.** `FEAT-LOOP-2026-0260/T03`; `GATE-01.md` clause 6; PLAN.md decisions 2, 3 and 8.
Surfaces: `specfuse/loop/lint_monitoring.py` `_check_components`; the dry-run branch in
`specfuse/monitor/cli.py` (`would be filed`); both `monitoring.yml.example` copies (canonical in
`.specfuse/`, packaged in `specfuse/loop/data/`, kept identical); `docs/concepts/monitoring-schema.md`
`## components[]`.

**Acceptance criteria.**

1. Red, then green: `tests/test_monitor_issue_cap_config.py` (new; classes `IssueCapLintTest`,
   `DryRunReportsCapTest`, `DocumentedTest`) fails on HEAD before the change and passes after
   it, together with `tests.test_lint_monitoring` and `tests.test_monitor_cli`.
2. `IssueCapLintTest`: `issue_cap: 5` gives no finding; `0`, `-1`, `true`, `2.5` and `"10"` each
   give one `ERROR:` naming the component and `issue_cap`.
3. `DryRunReportsCapTest`: a dry run with 25 findings and the default cap prints, for the
   component, `would create 10, would roll up 15` and makes no `gh` call.
4. `DocumentedTest`: both example files carry the same commented `issue_cap` line, and the
   schema doc names `issue_cap`, the default `10`, the `monitoring-finding-rollup` label and that
   closing the summary releases its fingerprints.
5. The packaged copy is produced by `bash scripts/sync-scaffold.sh` (it lists
   `monitoring.yml.example`) from the canonical one, and the two files are byte-identical.

**Do not touch.** The live filing path and summary handling (T01, T02).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If the sync script changes any file other than the packaged example,
keep only that file's change and say which others it touched in the RESULT.
