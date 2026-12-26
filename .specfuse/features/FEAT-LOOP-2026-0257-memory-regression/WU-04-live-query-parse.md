---
id: FEAT-LOOP-2026-0257/T04
type: human
status: done
attempts: 0
evidence: "La validation faite en ligne est acceptable"
planned_cost_usd: 0.00
---

# T04 — run the memory-regression query against a real workspace

**Objective.** You confirm Log Analytics parses the `memory-regression` query as T01 and T02 left
it, before the close can record `met`.

**Context.** `FEAT-LOOP-2026-0257/T04`; `GATE-01.md` clause 6; PLAN.md decision 8. Placed before the
close on purpose (`close-discipline.md` §2). The check is the opt-in class
`TestBuiltInQueriesRunAgainstLiveWorkspace` in `tests/test_app_insights_query_schema_check.py`,
which runs every built-in query with `| take 0` against a real workspace; read its skip reason for
the environment it needs. The workspace must have Container Insights (`KubePodInventory`, `Perf`)
and the App Insights tables (`AppRequests`, `AppDependencies`, `AppTraces`). It reads no data and
writes nothing.

**Acceptance criteria.**

1. On this feature's branch, with the class's environment set to such a workspace, run
   `python3 -m unittest tests.test_app_insights_query_schema_check.TestBuiltInQueriesRunAgainstLiveWorkspace -v`
   and record in `evidence` that the `memory-regression` query ran without error (the class not
   skipped), with the date.
2. If it fails, record the error in `evidence` and leave this unit blocked: the query goes back to
   T01/T02 before the close.

**Do not touch.** Any file: this unit only runs a read-only check.

**Verification.** The command in criterion 1.

**Escalation triggers.** No such workspace reachable: record that and decide with the operator
whether the close may list clause 6 as not verified.
