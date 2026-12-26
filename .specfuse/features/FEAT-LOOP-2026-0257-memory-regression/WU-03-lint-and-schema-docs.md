---
id: FEAT-LOOP-2026-0257/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
effort: medium
produces:
  - specfuse/loop/lint_monitoring.py
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
  - tests/test_lint_monitoring_memory_regression.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T16:32:58.291620+00:00
duration_seconds: 168.139
cost_usd: 0.381796
input_tokens: 42
output_tokens: 9869
---

# T03 — lint the check's keys and document it

**Objective.** `monitor-lint` rejects a malformed `memory-regression` check with a finding naming the
key, and the schema doc and example show how to declare one.

**Context.** `FEAT-LOOP-2026-0257/T03`; `GATE-01.md` clause 5 (lint, docs); PLAN.md decisions 1–5
and 9. Pattern: `_check_dependency_regression` and the shared `_check_deploy_window` in
`specfuse/loop/lint_monitoring.py`, `tests/test_lint_monitoring_resource_pressure.py`. Durations use
`parse_duration_seconds` and `DURATION_GRAMMAR`. Docs: `docs/concepts/monitoring-schema.md` is
canonical for the packaged copy under `specfuse/loop/data/docs/` — check `scripts/sync-scaffold.sh`
for the direction and run it; same for `.specfuse/monitoring.yml.example`. The doc row, beside
`http-status-regression` and `dependency-regression`, says: what the check compares and why at
equal age; that a pod's version comes from the role instance in the component's App Insights
telemetry (the Kubernetes default for the SDKs) and what the skip line means when it does not
match; the keys with defaults; the firing rule; one finding per component naming the newest
regressing release; the data sources (no new credential); and what is out of scope.

**Acceptance criteria.**

1. Red first: `tests/test_lint_monitoring_memory_regression.py` (new) fails on HEAD.
2. Each rule in `GATE-01.md` clause 5's lint sentence has a rejecting case whose finding names the
   key, and a valid check with every optional key set lints clean.
3. Regression on an existing valid fixture: the repo's `.specfuse/monitoring.yml.example` and an
   existing `http-status-regression` / `dependency-regression` check still lint clean.
4. The schema doc and its packaged copy are identical after the sync script and document the check
   as in Context; the example declares one commented `memory-regression` check.
5. `python3 -m unittest tests.test_lint_monitoring_memory_regression tests.test_lint_monitoring
   tests.test_memory_regression -b` passes, and so does every test module that compares the
   packaged docs or examples with their canonical copies.

**Do not touch.** The adapter (T01, T02); rules under `.specfuse/rules/`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** A docs-parity test that needs a file this unit does not list in `produces`:
add it and say so.
