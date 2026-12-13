---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_heartbeat_outcome -v -b"
cost_budget_usd: 24.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:33dcdb2d1c6b840cc6353618ffe334fc5f9dcff1:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:58e15fa93289676157a901961146e7fc36c31335:5b34668cbd3270700b80e318d44c8ed35ed9cb74:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:9b8bf38cc5edbcae1cde9b9cbcead7d4a4855d96:b851557ec220ffa7bd89af506712089670d73b57:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c4deecf52338f33e2e31ce3fa12570c9c1cbbfa8:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:e6031a21d6b4ab362e62f6c50b5f9b0062e7fe31:f97ad99b29268a96465b655d9160c3374d7a28f3:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-13T14:53:56.569397+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=1,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — the heartbeat check files outcome findings

## Definition of done

Every clause has a test class in `tests/test_heartbeat_outcome.py` (or, for clause 6, the
lint and contract test modules named there) that asserts its behaviour against the stub
transport. No test reaches Azure; clause 7 is the one live step.

1. **No outcome values, no change.** A `ScheduleHeartbeat` event carrying none of
   `consecutiveFailures`, `lastSucceededAt`, `lastFinishedAt`, `lastStartedAt` yields exactly
   the findings it yields today: no new finding, `silent-schedule` unchanged. The heartbeat
   query stays one query, now reading each schedule's latest event
   (`arg_max(TimeGenerated, Properties)`) with `first_heartbeat` kept for the grace rule, and
   projecting the four values.
2. **`failing-schedule`.** `consecutiveFailures` at or above the target's
   `max_consecutive_failures` (default `1`; `0` turns the finding off) files one
   `failing-schedule`: `consecutiveFailures: "2"` files one at the default, nothing with
   `max_consecutive_failures: 3`, nothing with `0`. An empty, missing or unparseable
   `consecutiveFailures` files nothing for this condition and is never read as `0`.
3. **`stuck-tick`.** Judged from the event's own `TimeGenerated`: it fires when
   `lastFinishedAt` is earlier than `lastStartedAt` (or empty while `lastStartedAt` is set)
   and an expected firing of the target's cron, under its dialect and timezone, lies after
   `lastStartedAt` and at or before the event's time. A tick that started and has no expected
   firing between `lastStartedAt` and the event's time files nothing. An unparseable time
   skips the condition.
4. **`no-recent-success`.** Never fires unless the target sets `success_within`; with it set,
   fires when `lastSucceededAt` is older than `success_within` before the event's time. Empty
   `lastSucceededAt` skips the condition.
5. **Findings.** Each of the three has its own `failure_class` and the signature
   `heartbeat:{name}`, built through `FailureArtifact.from_target`, so a failing and a silent
   job on one component, and two outcome findings on one target, fingerprint apart. Each
   finding's context carries the four values as received, the event time they came from, the
   target's thresholds, and a line saying the values lag the job by one tick. The check
   assigns no severity.
6. **Configuration.** A heartbeat target may set `ingestion_lag` (a duration): a target
   declaring `ingestion_lag: 1m` has a firing judged once 1 minute has passed since it; a target
   without it keeps the 5-minute default. `lint_monitoring` reports, naming the file and the
   key, an `ingestion_lag` or `success_within` that is not a valid duration and a
   `max_consecutive_failures` that is not an integer ≥ 0.
   `.specfuse/rules/design-for-diagnosis.md` (and its packaged copy) documents the four values
   as an optional extension of the heartbeat emission contract, that empty means unknown, and
   that outcome findings lag the job by one tick; `docs/concepts/monitoring-schema.md` (and its
   packaged copy) lists the new target keys and finding classes;
   `tests/test_heartbeat_emission_contract.py` holds the four value names in the adapter and the
   rule in step.
7. **Live parse.** The built-in heartbeat query, as changed, runs with `| take 0` against a real
   Log Analytics workspace without error (`TestBuiltInQueriesRunAgainstLiveWorkspace`), recorded
   by T05.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it
in `FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe
or reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: no default or severity flips for
  existing configuration (every new finding needs outcome values that no event carries today).
- **Flag-scope table (§3).** None: no behaviour flag.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- No unit runs against Azure; T05 is a human unit.

## Reflection notes

<written by the human at review time>
