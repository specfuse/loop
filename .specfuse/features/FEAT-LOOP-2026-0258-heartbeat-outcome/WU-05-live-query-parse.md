---
id: FEAT-LOOP-2026-0258/T05
type: human
status: done
attempts: 0
planned_cost_usd: 0.00
evidence: "Ran on 2026-12-13, on this feature's branch after T01-T03 (HEAD 346f92c6), SPECFUSE_LIVE_TESTS=1 with SPECFUSE_LIVE_WORKSPACE_ID set to the consumer's production Log Analytics workspace (the one its monitor queries; ID withheld, public repository): python3 -m unittest tests.test_app_insights_query_schema_check.TestBuiltInQueriesRunAgainstLiveWorkspace -v. test_every_built_in_query_resolves_in_the_workspace ... ok, Ran 1 test in 5.708s, OK (not skipped). Every built-in query, including the changed heartbeat query (summarize with max, min and arg_max(TimeGenerated, Properties), then project of the four outcome columns), ran with | take 0 without error. azure-monitor-query and azure-identity installed into .venv for the run. Executed by the operator's Claude session at the operator's instruction."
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
