---
id: FEAT-LOOP-2026-0258/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_heartbeat_outcome.py
model: sonnet
effort: high
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T14:15:35.485590+00:00
duration_seconds: 80.939
cost_usd: 0.404119
input_tokens: 18
output_tokens: 11354
---

# T02 — `stuck-tick`, `no-recent-success` and the findings' context

**Objective.** Add the other two outcome findings and give all three the context a diagnosis
needs, so the check reports a hung tick and a job that has not succeeded in too long, each
fingerprinted apart.

**Context.** `FEAT-LOOP-2026-0258/T02`; `GATE-01.md` clauses 3, 4 and 5; PLAN.md decision 1
(`stuck-tick` measured from the event's own time). T01 added the query columns, the constants
and `failing-schedule` in `specfuse/monitor/providers/azure_app_insights.py`; this unit extends
the same adapter there. "An expected firing after `lastStartedAt` has passed" is
`most_recent_firing(cron, dialect, timezone, event_time) > lastStartedAt`
(`specfuse/monitor/schedule.py`); no new schedule helper. Times are compared with the event's
`TimeGenerated`, never with the monitor's clock. A target without `cron` has no expected firing,
so `stuck-tick` is not evaluated for it. `success_within` is parsed with
`specfuse.monitor.durations.parse_duration_seconds`. This unit edits the files T01 created or
changed.

**Acceptance criteria.**

1. Red first: `StuckTickTest`, `NoRecentSuccessTest` and `OutcomeContextTest` are added to
   `tests/test_heartbeat_outcome.py` and fail on HEAD before the adapter change.
2. `StuckTickTest`, on an hourly cron: `lastStartedAt` 10:00, `lastFinishedAt` 09:05, event at
   11:00 files one `stuck-tick`; the same with the event at 10:30 files nothing (no expected
   firing after 10:00 yet); `lastFinishedAt` empty with `lastStartedAt` 10:00 and the event at
   11:00 files one; `lastFinishedAt` 10:20 (after the start) files nothing; an unparseable
   `lastStartedAt` files nothing.
3. `NoRecentSuccessTest`: with no `success_within`, an old `lastSucceededAt` files nothing;
   with `success_within: 6h`, `lastSucceededAt` seven hours before the event files one
   `no-recent-success`, five hours before files nothing; an empty `lastSucceededAt` files
   nothing.
4. The three outcome classes and `silent-schedule` on one target, and a failing and a silent
   target on one component, all have distinct fingerprints.
5. `OutcomeContextTest`: each outcome finding's context carries the four values as received
   (empty shown as unknown), the event time, the target's `max_consecutive_failures` and
   `success_within` (or their defaults), and a line saying the values lag the job by one tick.
   No severity is set by the check.
6. `python3 -m unittest tests.test_heartbeat_outcome -b` passes, with the other modules named in
   T01 criterion 6.

**Do not touch.** `lint_monitoring.py` and `ingestion_lag` (T03); the rules and docs (T04); the
query (T01's, final unless a test here proves a column missing — then say so in the notes).

**Verification.** The narrow tier for `implementation`, plus T01 criterion 6's modules.

**Escalation triggers.** If a fixture shows a generated job's values cannot satisfy clause 3 as
written (for example `lastStartedAt` always equal to the event time), block with the fixture:
the clause is the operator's.
