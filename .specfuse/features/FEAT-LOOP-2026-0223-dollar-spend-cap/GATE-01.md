---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_cost_cap -v -b"
cost_budget_usd: 26.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:562008e329cbcc063763b86567f018240ac60f13:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:a3e6bea013d000544772f0b1456586b3e80cf5e8:bbd1aea514612d76722a18c7aece7c767cf1a076:bc7027c17c0d5f1fb9431776f3b2fc0ef630194a:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c4deecf52338f33e2e31ce3fa12570c9c1cbbfa8:c517f30917173816767f01266eddcac496cb88f0:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-22T14:05:22.590543+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=7,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — an agent run can be capped in dollars

## Definition of done

Every clause has a test class in `tests/test_cost_cap.py` (or, for clauses 4 and 5, the test
modules named there) that asserts it. No test runs a real `claude` session: sessions are stub
runners returning a CLI JSON envelope.

1. **The cap binds on dollars.** With `budgets.max_cost_usd_per_run: 5` (or `--max-cost-usd 5`,
   which wins over the policy), a run whose items report `cost_usd` 2.00, 2.00, 2.00 starts the
   third item and no fourth (the total reached 6.00 ≥ 5 only after the third), and stops with
   `cap`. A run whose total stays below the cap is not stopped by it. With neither the key nor
   the flag set, cost never stops a run. A cap of `0`, a negative or a bool from the policy file
   is not a cap (as for the other budgets).
2. **The cap reads `total_cost_usd`.** `specfuse.agent.invoke.usage_cost_usd` returns the
   envelope's `total_cost_usd` as parsed by `run_claude`, and `0.0` for `None` usage or an
   envelope without it. Each provider that runs a `claude` session — bugs, feature,
   findings-diagnose, findings-autofix, triage — reports that figure as `ActionOutcome.cost_usd`
   on every outcome where it reports `spend` today; a provider that runs no session reports `0.0`.
3. **Tokens unchanged.** `max_tokens_per_run` and `--max-tokens` stop a run exactly as before, on
   the same four-field count (#3522); with both caps set, whichever is reached first stops it.
4. **Summary and budgets line.** `RunSummary.cost_spent_usd` is the run's summed cost, the printed
   summary carries `cost spent:` with that figure as dollars to two places, next to an unchanged
   `tokens spent:` line, and the run's `budgets:` line names `max_cost_usd` with its value and
   source (`flag`, `policy` or `none`). (`tests/test_cost_cap.py`, `tests/test_agent_run.py`.)
5. **Validation and migration.** `validate_agent_policy` reports no finding for a policy whose
   budgets declare `max_cost_usd_per_run` and no `max_tokens_per_run`; reports an `ERROR:` naming
   both keys for a policy declaring neither; reports an `ERROR:` naming `max_cost_usd_per_run` for
   a value that is not a number > 0 (a string, `0`, a negative, a bool). Every existing policy that
   validated before still validates with the same findings. `.specfuse/agent-policy.yml.example`
   declares the key with a comment saying what it caps and how to move a token cap to it.
   (`tests/test_cost_cap.py`, `tests/test_agent_policy*.py`.)
6. **Proposal and review.** `propose_policy_defaults` proposes `max_cost_usd_per_run` as the p90
   passing implementation attempt's cost × 1.5, rounded to cents, with evidence naming the p90 and
   the attempt count, and proposes nothing for it when there is no such history;
   `review_agent_policy` returns an entry for `budgets.max_cost_usd_per_run` (kind `measured`);
   the `derive-agent-policy` skill (`SKILL.md` and `PROMPT.md`, under `plugins/` and its
   `.specfuse/skills/` copy) proposes the key and states the migration path.
   (`tests/test_policy_proposals.py`, `tests/test_policy_review.py`, and the skill's tests.)

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: no existing policy changes behaviour
  (the new key is absent from every policy today, and absent means no cost cap).
- **Flag-scope table (§3).** `--max-cost-usd` applies to one `specfuse-agent run` only, as
  `--max-tokens` does.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
