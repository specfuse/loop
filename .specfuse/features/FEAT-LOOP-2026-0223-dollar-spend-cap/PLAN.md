---
feature_id: FEAT-LOOP-2026-0223
title: Dollar-denominated run spend cap
slug: dollar-spend-cap
branch: feat/FEAT-LOOP-2026-0223-dollar-spend-cap
roadmap_goal: An agent run can be capped in dollars, on the same `total_cost_usd` figure each session reports and the run summary prints, so the cap keeps the meaning the operator gave it whatever the cache mix.
autonomy_default: auto
status: active
github_issue: 3730
planned_cost_usd: 19.00
---

# Plan: Dollar-denominated run spend cap

`budgets.max_tokens_per_run` is the agent run's only spend cap, and operators derive it from a
dollar figure at an assumed tokens-per-dollar rate. Since #3522 it counts all four usage token
fields, cache reads included, at full weight. Cache reads cost about a tenth of uncached input and
are 85–93% of the count, so a cap derived from dollars now binds after one or two items (#3730: a
consumer's run stopped after two `/fix-bug` sessions; a one-minute session that changed nothing
counted 712k tokens). Every session's envelope already carries `total_cost_usd`, which
`specfuse/agent/invoke.py` parses into `usage["cost_usd"]`; nothing sums it. This feature adds a
cap budgeted on that figure, reports it in the run summary, and teaches the policy tooling to
propose and review it. The token cap stays.

## Decisions (2026-12-22)

The roadmap detail section and #3730 answered the elicitation questions (goal, user, scope). The
operator delegated every decision to the drafter's recommendation ("run all features on your own
… based on your recommendations"); each is recorded here as an assumption for review.

1. **Key `budgets.max_cost_usd_per_run`, flag `--max-cost-usd`.** A number > 0 (int or float, not
   a bool), in US dollars. The flag wins over the policy, as `--max-tokens` does.
2. **The two caps coexist; either one stops the run.** `max_tokens_per_run` keeps its meaning and
   its counting (#3522). A policy must declare at least one of the two: `validate_agent_policy`
   accepts one that declares only `max_cost_usd_per_run`, and an error for a policy declaring
   neither names both keys. That is the migration path: add the dollar cap, then drop the token
   cap or leave it as a backstop. Making the token key optional only when the cost key is present
   keeps every existing policy valid unchanged.
3. **Cost travels beside tokens, not instead of them.** `ActionOutcome` gains `cost_usd: float =
   0.0`; `specfuse.agent.invoke.usage_cost_usd(usage)` returns the envelope's `cost_usd`, `0.0`
   for `None` or a missing figure. Every provider that runs a `claude` session reports both, at
   the sites that report `spend` today. `RunBudget` gains `max_cost_usd`, `record_cost` and
   `cost_spent_usd`, checked in `may_start_next_item` with the other caps.
4. **Checked at item boundaries, like every other cap** (FEAT-2026-0049 D3): an item in flight is
   never interrupted, so a run can overshoot by one item. The summary prints the real total, not
   the cap, so an overshoot is visible.
5. **The summary prints `cost spent: $X.XX`** next to `tokens spent`, and the budgets line names
   `max_cost_usd` with its source (`flag`, `policy`, `none`).
6. **Proposal: the p90 passing implementation attempt's cost × 1.5, rounded to cents**, the same
   evidence and headroom `_propose_max_tokens_per_run` uses, without the assumed tokens-per-dollar
   conversion; its kind in `policy_review` is `measured`. The token proposal stays as it is.
7. **Out of scope:** daily or cross-run cost accounting (#3646); changing what `max_tokens_per_run`
   counts; the driver's own `cost_budget_usd` gate brake; changing this repository's own
   `.specfuse/agent-policy.yml` budgets (the operator's, through `derive-agent-policy`; a
   post-merge checklist item).
8. **Autonomy `auto`.** The feature edits agent code, policy tooling and skill text, no judge-path
   surface, so the terminal judge writes the verdict from evidence.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "max_tokens_per_run\|total_cost_usd\|usage_spend\|cost_usd" specfuse/agent specfuse/loop/agent_policy.py specfuse/loop/policy_proposals.py specfuse/loop/policy_review.py specfuse/monitor/autofix_run.py`.
- **Verdict:** no run-level dollar cap exists. Reused, not rebuilt: the envelope parse
  (`invoke._parse_envelope` already stores `cost_usd`), the cap plumbing (`RunBudget`,
  `_positive_int_budget`'s flag-wins resolution, `describe_budget_sources`), the proposal evidence
  (`events_stats.collect` p90 in `_propose_max_tokens_per_run`) and the review table
  (`policy_review._IN_SCOPE_KEYS`).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped. The cap's only effect is the existing `cap` stop reason.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0223/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0223/T02
        file: WU-02-provider-cost.md
        depends_on: [FEAT-LOOP-2026-0223/T01]
      - id: FEAT-LOOP-2026-0223/T03
        file: WU-03-policy-validation.md
        depends_on: [FEAT-LOOP-2026-0223/T01]
      - id: FEAT-LOOP-2026-0223/T04
        file: WU-04-propose-and-review.md
        depends_on: [FEAT-LOOP-2026-0223/T03]
      - id: FEAT-LOOP-2026-0223/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0223/T02, FEAT-LOOP-2026-0223/T04]
```

## Post-merge checklist

- A real `specfuse-agent` run with `budgets.max_cost_usd_per_run` set stops with `cap` once its
  summed `cost spent` reaches the figure, and the summary's dollar figure agrees with the sessions'
  own `total_cost_usd` values.
- Run `/derive-agent-policy` review mode on this repository and on the consumer from #3730, and
  move their budgets to the dollar cap.

## Notes

- Ceremony: four implementation units, so one gate and one terminal `close`
  (`docs/methodology.md` §6).
- T02 and T03 both start from T01's `ActionOutcome`/`RunBudget` shape and touch different files,
  so they can run in either order; T04 needs T03's validation rule for the example file.
