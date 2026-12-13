---
feature_id: FEAT-LOOP-2026-0258
title: Heartbeat outcome findings — failing, stuck and long-unsuccessful schedules, and a per-target ingestion allowance
slug: heartbeat-outcome
branch: feat/FEAT-LOOP-2026-0258-heartbeat-outcome
roadmap_goal: A scheduled job that keeps failing, hangs, or has not succeeded in too long becomes a monitoring finding with coordinates instead of passing the heartbeat check as healthy, and a slow-ingesting component can widen its own allowance instead of filing false silent-schedule findings.
autonomy_default: auto
status: active
github_issue: 3754
planned_cost_usd: 18.50
---

# Plan: Heartbeat outcome findings

The `heartbeat` check reads the `ScheduleHeartbeat` event only to see that a schedule fired:
`_heartbeat_query` keeps the first and last heartbeat time per `scheduleName` and nothing else,
so a job that fires on time and fails every time passes (#3754). Generated scheduled jobs now
put their outcome on that same event — `consecutiveFailures`, `lastSucceededAt`,
`lastFinishedAt`, `lastStartedAt` — each the value from before the tick that logs the event (one
tick behind), empty when unknown. This feature turns those into three findings. It also lets a
heartbeat target override the fixed five-minute ingestion allowance (#3698), which touches the
same targets, adapter and lint path.

## Decisions (2026-12-13)

The roadmap detail section and #3754 answered the elicitation questions (goal, user, scope,
defaults, severity posture). The operator chose each decision below in the drafting interview.

1. **`stuck-tick` is measured from the event's own time** (operator: A). It fires when the
   last tick started and did not finish (`lastFinishedAt` earlier than `lastStartedAt`, or
   empty) and an expected firing of the target's cron lies after `lastStartedAt` and at or
   before the event's `TimeGenerated`: with the one-tick lag, the first event after a tick that
   did not finish by the next firing. Not "two firings" (the literal acceptance line in #3754),
   which reports a hang one period later. Generated jobs run under a job lock, so ticks do not
   legitimately overlap; an `allow_overlap` key is a follow-up if a consumer needs it.
2. **`ingestion_lag` is a per-target key** (operator: A), next to `cron`,
   `max_consecutive_failures` and `success_within`, defaulting to `HEARTBEAT_INGESTION_LAG`
   (5 minutes). Not check-level, not both.
3. **The query's live verification is split** (operator: C). Before the close, a human unit runs
   the existing opt-in `TestBuiltInQueriesRunAgainstLiveWorkspace` (`| take 0` against a real
   workspace) so a query App Insights cannot parse is caught before `met` (LEARNINGS
   `[FEAT-LOOP-2026-0204/G1-CLOSE]`). Findings from real outcome data wait for the post-merge
   checklist: they need a generated job that has actually failed or hung.
4. **Autonomy `auto`** (operator: A). The terminal judge writes the verdict from evidence. T04
   edits `.specfuse/rules/design-for-diagnosis.md` and its packaged copy, judge-path surfaces,
   so the terminal judge-editing stop halts before the close at any autonomy; the operator
   clears it with `judge_edit_acknowledged`.
5. **From #3754, unchanged:** severity is not assigned by the check (the diagnosis's
   `SEVERITY_RUBRIC` judges it from the context); `max_consecutive_failures` defaults to 1, 0
   turns `failing-schedule` off; `no-recent-success` is off unless `success_within` is set;
   empty, missing or unparseable values mean unknown and skip the condition that needs them;
   each finding has its own `failure_class` with a `heartbeat:{name}` signature.
6. **Out of scope:** per-job importance tiers; a check-level `ingestion_lag` default; an
   `allow_overlap` key; the `derive-monitoring` audit noting heartbeats without outcome values
   (optional in #3754 — a follow-up issue); any other telemetry provider.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "HEARTBEAT_INGESTION_LAG\|max_consecutive_failures\|success_within" specfuse docs .specfuse/rules`,
  plus reading `fingerprint_artifact`, `_check_targets` in `lint_monitoring.py` and
  `specfuse/monitor/schedule.py`.
- **Verdict:** nothing alerts on a schedule's outcome, and no per-target ingestion allowance
  exists (one constant, `azure_app_insights.py:1037`). Reused, not rebuilt: the duration grammar
  (`specfuse.monitor.durations.parse_duration_seconds`, already used by `queue-stalled` and
  `backlog-stalled` targets); `FailureArtifact.from_target` with a per-class signature
  (`fingerprint_artifact` already includes `failure_class`, so classes fingerprint apart);
  `most_recent_firing` for "an expected firing after `lastStartedAt` has passed".

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped; findings carry context and the diagnosis assigns
severity as today.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0258/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0258/T02
        file: WU-02-stuck-and-success.md
        depends_on: [FEAT-LOOP-2026-0258/T01]
      - id: FEAT-LOOP-2026-0258/T03
        file: WU-03-ingestion-lag-and-lint.md
        depends_on: [FEAT-LOOP-2026-0258/T02]
      - id: FEAT-LOOP-2026-0258/T04
        file: WU-04-contract-docs.md
        depends_on: [FEAT-LOOP-2026-0258/T03]
      - id: FEAT-LOOP-2026-0258/T05
        file: WU-05-live-query-parse.md
        depends_on: [FEAT-LOOP-2026-0258/T02]
      - id: FEAT-LOOP-2026-0258/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0258/T04, FEAT-LOOP-2026-0258/T05]
```

## Post-merge checklist

- Real outcome data: once a generated scheduled job in a consumer workspace has failed or hung,
  a monitor run files `failing-schedule` (or `stuck-tick`) for it with the four values in the
  context, and a healthy job on the same component files nothing.
- Open a follow-up issue for the `derive-monitoring` audit to note components whose heartbeat
  carries no outcome values (#3754, optional item).

## Notes

- Ceremony: four implementation units and one human unit, so one gate and one terminal `close`
  (`docs/methodology.md` §6).
- T02 and T03 both edit `azure_app_insights.py`, so they run in sequence.
- Stubs are the seam, not the system (LEARNINGS `[FEAT-LOOP-2026-0046/G1-CLOSE]`): every unit
  runs against the stub transport; T05 is where the query meets App Insights.
