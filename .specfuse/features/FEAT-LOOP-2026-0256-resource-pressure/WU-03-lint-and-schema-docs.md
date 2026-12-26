---
id: FEAT-LOOP-2026-0256/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/lint_monitoring.py
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
  - tests/test_lint_monitoring_resource_pressure.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T16:08:56.734340+00:00
duration_seconds: 47.007
cost_usd: 0.252142
input_tokens: 22
output_tokens: 6124
---

# T03 — lint the check's keys and document it

**Objective.** `monitor-lint` rejects a malformed `resource-pressure` check with a finding naming the
key, and the schema doc and example show how to declare one.

**Context.** `FEAT-LOOP-2026-0256/T03`; `GATE-01.md` clause 5 (lint, docs); PLAN.md decisions 1 and
3. Pattern: `tests/test_lint_monitoring_heartbeat_keys.py` and the heartbeat key checks in
`specfuse/loop/lint_monitoring.py`. Docs: `docs/concepts/monitoring-schema.md` is canonical for the
packaged copy under `specfuse/loop/data/docs/` — check `scripts/sync-scaffold.sh` for the direction
and run it; same for `.specfuse/monitoring.yml.example`. The doc says what each class means, the
four keys with defaults, that the data is Container Insights in the component's workspace (no new
credential), and that CPU and node pressure are out of scope.

**Acceptance criteria.**

1. Red first: `tests/test_lint_monitoring_resource_pressure.py` (new) fails on HEAD.
2. A `resource-pressure` check without `targets`, a target without `namespace` or `name`, `window:
   "soon"`, `sustain: "x"`, `memory_ratio` of `0`, `1.5` or `"high"`, and `max_restarts` of `0` or
   `"3"` each yield one finding naming the file and the key; a valid check at check and target level
   yields none.
3. The schema doc (both copies) names `resource-pressure`, the three failure classes and the four
   keys; the example file declares one commented `resource-pressure` check and still lints clean.
4. `python3 -m unittest tests.test_lint_monitoring_resource_pressure tests.test_resource_pressure -b`
   passes, and so do, by name: `tests.test_lint_monitoring`, `tests.test_lint_monitoring_heartbeat_keys`,
   `tests.test_scaffold_data_in_sync`.

**Do not touch.** The adapter (T01, T02); `.specfuse/rules/` (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4, plus
`bash scripts/smoke-test.sh`'s `monitoring-example-lint` gate command.

**Escalation triggers.** If the sync script copies in the opposite direction from the one assumed
here, follow the script and say so.
