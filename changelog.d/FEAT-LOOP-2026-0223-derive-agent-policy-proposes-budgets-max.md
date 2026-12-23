---
class: added
trace: FEAT-LOOP-2026-0223
---
`derive-agent-policy` proposes `budgets.max_cost_usd_per_run` as the p90 passing implementation attempt's cost times 1.5, rounded to cents, with the p90 and attempt count as evidence, and `review_agent_policy` returns a `budgets.max_cost_usd_per_run` entry (kind `measured`); the skill states the migration from a token cap. (#3730)
