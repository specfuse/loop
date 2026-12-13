---
id: FEAT-LOOP-2026-0258/T05
type: human
status: blocked_human
attempts: 0
planned_cost_usd: 0.00
---

# T05 — run the changed heartbeat query against a real workspace

**Objective.** You confirm App Insights parses the heartbeat query as T01 and T02 left it, before
the close can record `met` — the failure FEAT-LOOP-2026-0204 shipped past every offline test.

**Context.** `FEAT-LOOP-2026-0258/T05`; `GATE-01.md` clause 7; PLAN.md decision 3. Placed before
the close on purpose (`close-discipline.md` §2): the driver halts here and dispatches nothing.
The check is the existing opt-in class `TestBuiltInQueriesRunAgainstLiveWorkspace` in
`tests/test_app_insights_query_schema_check.py`, which runs every built-in query with `| take 0`
against a real Log Analytics workspace; read its skip reason for the environment it needs. It
reads no data and writes nothing. Real findings from outcome data are a post-merge item, not
this unit.

**Acceptance criteria.**

1. On this feature's branch, with the class's environment set, run
   `python3 -m unittest tests.test_app_insights_query_schema_check.TestBuiltInQueriesRunAgainstLiveWorkspace -v`
   and record in `evidence` that the heartbeat query ran without error (the class not skipped),
   with the date.
2. If the heartbeat query fails, record the error in `evidence` and leave this unit blocked: the
   query goes back to T01's owner before the close.

**Do not touch.** Any file: this unit only runs a read-only check.

**Verification.** The command in criterion 1.

**Escalation triggers.** No workspace reachable: record that in `evidence` and decide with the
operator whether the close may list clause 7 as not verified.
