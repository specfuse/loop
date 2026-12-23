---
class: changed
trace: FEAT-LOOP-2026-0223
---
`validate_agent_policy` no longer requires `budgets.max_tokens_per_run`: a policy must declare at least one of `max_tokens_per_run` and `max_cost_usd_per_run`, and the error for a policy declaring neither names both keys. Every policy that validated before still validates with the same findings; to migrate a token cap that was derived from dollars, add the dollar cap and drop or raise the token cap. (#3730)
