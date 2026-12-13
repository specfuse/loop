---
id: FEAT-LOOP-2026-0258/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - specfuse/loop/lint_monitoring.py
  - tests/test_heartbeat_outcome.py
  - tests/test_lint_monitoring_heartbeat_keys.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T14:16:57.098238+00:00
duration_seconds: 77.2
cost_usd: 0.315019
input_tokens: 18
output_tokens: 6340
---

# T03 — per-target `ingestion_lag`, and the lint for the three new keys

**Objective.** Let a heartbeat target override the five-minute ingestion allowance (#3698), and
make `monitor-lint` reject a malformed `ingestion_lag`, `success_within` or
`max_consecutive_failures` before a run reads it.

**Context.** `FEAT-LOOP-2026-0258/T03`; `GATE-01.md` clause 6; PLAN.md decision 2 (per-target
key). The adapter judges a firing at `reference_time - HEARTBEAT_INGESTION_LAG`
(`azure_app_insights.py`, `fetch_failures`); per target it uses that target's `ingestion_lag`
when set. `lint_monitoring.py`'s `_check_targets` already validates `queue-stalled` and
`backlog-stalled` durations with `parse_duration_seconds` and `DURATION_GRAMMAR`; follow that
shape for `heartbeat` targets. This unit edits files earlier units created or changed.

**Acceptance criteria.**

1. Red first: `IngestionLagTest` in `tests/test_heartbeat_outcome.py` and
   `tests/test_lint_monitoring_heartbeat_keys.py` (new) fail on HEAD before the change.
2. `IngestionLagTest`: a target declaring `ingestion_lag: 1m` with a missed firing 61 seconds
   before the reference time files `silent-schedule`; without the key the same firing is not
   judged yet (the 5-minute default), and a firing 6 minutes old is judged.
3. Lint: `ingestion_lag: soon`, `success_within: 1 day` and `max_consecutive_failures` of `-1`,
   `1.5`, `"2"` and `true` are each one finding naming the file, the target index and the key;
   `ingestion_lag: 2m`, `success_within: 6h` and `max_consecutive_failures: 0` are clean.
4. `python3 -m unittest tests.test_heartbeat_outcome tests.test_lint_monitoring_heartbeat_keys -b`
   passes, with T01 criterion 6's modules and the existing `lint_monitoring` test modules.

**Do not touch.** The rules and docs (T04); the outcome findings' logic (T01, T02).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If an existing `monitoring.yml` in this repository (an example or a
fixture) fails the new lint, block and name it rather than loosening the check.
