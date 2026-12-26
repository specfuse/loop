---
id: FEAT-LOOP-2026-0263/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
effort: medium
produces:
  - specfuse/loop/lint_plan.py
  - tests/test_lint_unit_waits.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T19:14:32.813239+00:00
duration_seconds: 138.437
cost_usd: 0.383608
input_tokens: 30
output_tokens: 11275
---

# T06 — lint `waits:` and `wait_checks:`

**Objective.** A malformed `waits:` block or `wait_checks:` entry is reported at lint time, naming the
key, instead of surfacing mid-run.

**Context.** `FEAT-LOOP-2026-0263/T06`; `GATE-01.md` clause 7 (the lint sentences); PLAN.md decisions
2–4. WU front matter is type-checked by `wu_frontmatter_errors` in `specfuse/loop/lint_plan.py`; the
human-unit rules near the `evidence:` check are the pattern for per-type rules. `lint_plan` must read
`verification.yml` to resolve `check` names; find how other lint rules reach the verification config
(for example the `gate_set` or `oracles` name checks) and reuse that path. Durations:
`parse_duration_seconds`.

**Acceptance criteria.**

1. Red first: `tests/test_lint_unit_waits.py` (new) fails on HEAD.
2. A rejecting case, with a finding naming the key, for each rule in `GATE-01.md` clause 7's lint
   sentences; a unit with every `waits:` key well formed, and one with `status: waiting`, lint clean.
3. Regression on an existing valid fixture: `FEAT-LOOP-2026-0001-health-endpoint` and this repo's
   `.specfuse/verification.yml` still lint clean.
4. `python3 -m unittest tests.test_lint_unit_waits tests.test_unit_waits -b` passes, and so do the
   `lint_plan` test modules.

**Do not touch.** The driver's run loop (T01–T03).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If `lint_plan` cannot read `verification.yml` without a new dependency
direction, block and say which module would have to import which.
