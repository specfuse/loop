---
class: added
trace: FEAT-LOOP-2026-0223
---
An agent run can be capped in dollars: `budgets.max_cost_usd_per_run` in `agent-policy.yml` (a number > 0, US dollars) and the `specfuse-agent run --max-cost-usd` flag, which wins over the policy as `--max-tokens` does and refuses `nan`, `inf`, zero and negatives. The cap sums each session's `total_cost_usd`, is checked between items like every other cap, and stops the run with `cap`; `max_tokens_per_run` is unchanged and either cap stops the run. The run's `budgets:` line now names `max_cost_usd` with its source (`flag`, `policy` or `none`). (#3730)
