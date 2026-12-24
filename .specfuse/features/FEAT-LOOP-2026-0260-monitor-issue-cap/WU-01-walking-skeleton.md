---
id: FEAT-LOOP-2026-0260/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
produces:
  - specfuse/monitor/cli.py
  - specfuse/monitor/issues.py
  - tests/test_monitor_issue_cap.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T13:03:33.369400+00:00
duration_seconds: 60.271
cost_usd: 0.358498
input_tokens: 22
output_tokens: 8980
---

# T01 — walking skeleton: the cap holds and the overflow lands in one summary issue

**Objective.** Wire the thinnest path end to end: a run whose component yields more new
fingerprints than the cap creates exactly the cap's worth of issues, files the rest into one new
summary issue for that component, reports `rolled up N`, exits 1, and advances the watermark.
This makes the gate's oracle, `tests/test_monitor_issue_cap.py`, exist and pass. This is the
tracer bullet: finding and updating an existing summary, held fingerprints and summary errors
are T02; the `issue_cap` lint, dry run and docs are T03. Stubs are permitted in this unit only:
the run may always create a new summary.

**Context.** `FEAT-LOOP-2026-0260/T01`; `GATE-01.md` clauses 1 and 2; PLAN.md decisions 1, 2, 3,
5 and 6; issue #3593. Surfaces:
- `specfuse/monitor/issues.py`: `record_finding(..., allow_create: bool = True)`; with `False`
  and no existing issue it makes no `gh` write and returns `None`. New `ROLLUP_LABEL =
  "monitoring-finding-rollup"`, a `_rollup_marker(component)` and a `record_rollup(component,
  entries, repo, *, runner, now, ensure_label)` that creates the summary issue (title naming the
  component and the count; body with the marker, a meta block and a table of fingerprint, title,
  occurrences, first seen, last seen) and returns its number.
- `specfuse/monitor/cli.py`: `DEFAULT_ISSUE_CAP = 10`; a per-component `created` count kept
  across the environment loop; past the cap call `record_finding(..., allow_create=False)` and,
  when it returns `None`, collect the finding as a rollup entry (title from
  `issues._render_title`, occurrences and first seen from `_aggregate_seen`); after the
  component's findings, one `record_rollup` call when there are entries; the summary line gains
  `, rolled up R (summary #N)`; the run returns 1 when any component rolled up.

**Acceptance criteria.**

1. Red, then green: `tests/test_monitor_issue_cap.py` (new; classes `CapHoldsTest`,
   `ReportedAndNonZeroTest`) fails on HEAD before the code and passes after it, together with
   `tests.test_monitor_one_issue_per_fingerprint`, `tests.test_monitor_cli` and
   `tests.test_monitor_check_isolation`.
2. `CapHoldsTest` (clause 1): 25 new fingerprints and no `issue_cap` give 10 finding creates and
   one summary create whose body lists the other 15 fingerprints with title, occurrence count
   and first seen; `issue_cap: 3` gives 3 and 22; a second component gets its own 10; a finding
   whose issue already exists is updated and leaves the count unchanged.
3. `ReportedAndNonZeroTest` (clause 2): the summary line, exit code 1 and the rewritten
   watermark for the overflow run; no `rolled up` text and today's exit code without overflow.

**Do not touch.** `lint_monitoring.py`, the examples and docs (T03); summary lookup and update
(T02); fingerprinting and the comment throttle.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If `record_finding` cannot report "would create" without a second
listing call, use the listing it already does and say how in the RESULT; if that needs more than
the one `allow_create` parameter, block and describe the shape.
