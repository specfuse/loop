---
id: FEAT-LOOP-2026-0223/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
produces:
  - specfuse/agent/invoke.py
  - specfuse/agent/budget.py
  - specfuse/agent/run.py
  - specfuse/agent/providers/bugs.py
  - specfuse/loop/agent_policy.py
  - tests/test_cost_cap.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T13:38:02.106309+00:00
duration_seconds: 69.274
cost_usd: 0.388577
input_tokens: 32
output_tokens: 10280
---

# T01 — walking skeleton: a dollar cap that stops a bug-lane run

**Objective.** Wire the thinnest path end to end: `budgets.max_cost_usd_per_run` (or
`--max-cost-usd`) becomes a `RunBudget` cap, the bug provider reports each session's
`total_cost_usd` as `ActionOutcome.cost_usd`, `run_agent` sums it and stops with `cap`, and the
summary prints it. This makes the gate's oracle, `tests/test_cost_cap.py`, exist and pass. This
is the tracer bullet: the other providers (T02), the validator and example file (T03) and the
proposal and review (T04) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0223/T01`; `GATE-01.md` clauses 1, 2 (bug provider only), 3 and 4;
PLAN.md decisions 1, 3, 4 and 5; issue #3730. Surfaces:
- `specfuse/agent/invoke.py`: `_parse_envelope` already stores `total_cost_usd` as
  `usage["cost_usd"]`. Add `usage_cost_usd(usage) -> float` beside `usage_spend` (and to
  `__all__`).
- `specfuse/agent/budget.py`: `RunBudget` gains `max_cost_usd: Optional[float] = None`,
  `record_cost(amount)`, `cost_spent_usd`; `may_start_next_item` returns `False` once
  `cost_spent_usd >= max_cost_usd`.
- `specfuse/loop/agent_policy.py`: `resolve_max_cost_usd(flag, path)` — the flag if given, else
  `budgets.max_cost_usd_per_run` when it is an int or float > 0 and not a bool, else `None`
  (mirror `_positive_int_budget`; do not widen that helper's int-only rule for the other keys).
- `specfuse/agent/run.py`: `ActionOutcome.cost_usd: float = 0.0`; `run_agent(max_cost_usd=...)`
  resolves the cap, passes it to `RunBudget`, adds `max_cost_usd` to `describe_budget_sources`,
  calls `budget.record_cost(outcome.cost_usd)` where it calls `record_tokens`; `RunSummary` gains
  `cost_spent_usd: float = 0.0`; `_format_summary` prints `cost spent:       $X.XX` after
  `tokens spent:`; `main()` adds `--max-cost-usd` (`type=float`).
- `specfuse/agent/providers/bugs.py`: every outcome that sets `spend=usage_spend(...)` also sets
  `cost_usd=usage_cost_usd(...)` from the same usage.

Follow the stub-runner pattern of `tests/test_policy_budgets_applied.py` and
`tests/test_agent_budget.py`.

**Acceptance criteria.**

1. Red first: `tests/test_cost_cap.py` (new) is written before the code, and
   `python3 -m unittest tests.test_cost_cap -b` fails on HEAD. Its classes include
   `UsageCostTest`, `RunBudgetCostCapTest`, `PolicyCostCapTest`, `FlagWinsTest`,
   `TokenCapUnchangedTest`, `SummaryCostTest` and `BugProviderCostTest`.
2. `UsageCostTest`: `usage_cost_usd` of a `run_claude` result whose envelope carries
   `"total_cost_usd": 1.25` is `1.25`; of `None` and of a usage without `cost_usd` it is `0.0`. `BugProviderCostTest`: a bug item
   whose stub session returns `total_cost_usd: 0.42` yields an outcome with `cost_usd == 0.42` and
   the same `spend` as before.
3. `RunBudgetCostCapTest` and `PolicyCostCapTest` (clause 1): with the cap at 5 and items costing
   2.00 each, the run starts exactly three items and stops with `cap`; with items costing 1.00 and
   three items available it drains; with no key and no flag, cost never stops it; a policy value
   of `0`, `-1`, `true` or `"5"` yields no cost cap. `FlagWinsTest`: `--max-cost-usd 1` with a
   policy of 100 stops after the first 2.00 item.
4. `TokenCapUnchangedTest` (clause 3): the existing token cap still stops a run on the four-field
   count; with both caps set, the one reached first stops it (one case each way).
5. `SummaryCostTest` (clause 4): `RunSummary.cost_spent_usd` equals the summed costs (including an
   overshoot past the cap); the formatted summary has a `cost spent:` line with `$6.00` and an
   unchanged `tokens spent:` line; the `budgets:` line contains `max_cost_usd=5` with
   `(policy)`, `(flag)` or `max_cost_usd=unbounded (none)` as the case may be.
6. `python3 -m unittest tests.test_cost_cap -b` passes, and so do the modules this change can
   break, run by name: `tests.test_agent_budget`, `tests.test_agent_run`,
   `tests.test_policy_budgets_applied`, `tests.test_agent_invoke_usage`,
   `tests.test_agent_provider_bugs`, `tests.test_agent_run_progress` (the narrow tier selects only
   `produces:` modules).

**Do not touch.** The other providers (T02); `validate_agent_policy`, `_REQUIRED_BUDGET_FIELDS`
and `.specfuse/agent-policy.yml.example` (T03); `policy_proposals.py`, `policy_review.py` and the
`derive-agent-policy` skill (T04); what `usage_spend` counts.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 6, plus:
`python3 -c "from specfuse.agent.invoke import usage_cost_usd; from specfuse.loop.agent_policy import resolve_max_cost_usd"`.

**Escalation triggers.** If an existing test pins `RunSummary`'s field order positionally or the
exact summary text in a way that an added line breaks, change only that assertion's expected text
and say so in the RESULT; if it pins something else (a consumer parsing the summary), block and
name it.
