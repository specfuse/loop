<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0223

Proof gaps with correct code (`GATE-01.md`, "How a mutation probe counts"). Each was found in a
copy of the tree by one text substitution, run against the four `tests/test_cost_cap*.py` modules
and `tests.test_agent_run`; each left them passing (exit 0), and the unmodified code behaves as the
clause says.

### No test fails when `main` stops passing `--max-cost-usd` to `run_agent` (clause 1)

**Tracked as #3805.**

**Criterion (verbatim).** "With `budgets.max_cost_usd_per_run: 5` (or `--max-cost-usd 5`, which
wins over the policy), a run whose items report `cost_usd` 2.00, 2.00, 2.00 starts the third item
and no fourth"

**Evidence.** Deleting `max_cost_usd=args.max_cost_usd,` from the `run_agent(...)` call in
`specfuse/agent/run.py` `main` leaves the suite passing. `FlagWinsTest` and `FlagValueRuleTest`
reach `run_agent(max_cost_usd=...)` and the parser separately; nothing runs the flag from argv
through `main`.

**Re-run condition.** A test that calls `main(["run", "--max-cost-usd", "5", ...])` with a stub
provider reporting 2.00 per item and asserts the run stops after three items, and fails under that
deletion.

### No test fails when the proposal is rounded to a tenth instead of cents (clause 6)

**Tracked as #3806.**

**Criterion (verbatim).** "`propose_policy_defaults` proposes `max_cost_usd_per_run` as the p90
passing implementation attempt's cost × 1.5, rounded to cents"

**Evidence.** Replacing `round(p90_cost * _TOKEN_BUDGET_HEADROOM, 2)` with `..., 1)` in
`_propose_max_cost_usd_per_run` leaves the suite passing: the fixture's p90 is $3.60, and 3.60 ×
1.5 is 5.4 at either precision.

**Re-run condition.** A `CostProposalTest` fixture whose p90 times 1.5 has a nonzero hundredths
digit (for example a p90 of $3.34, giving 5.01 at two places and 5.0 at one), asserting the
two-place value, that fails under that substitution.

### No test fails when the bugs provider drops the cost from its superseded or non-merged outcomes (clause 2)

**Tracked as #3807.**

**Criterion (verbatim).** "Each provider that runs a `claude` session — bugs, feature,
findings-diagnose, findings-autofix, triage — reports that figure as `ActionOutcome.cost_usd` on
every outcome where it reports `spend` today"

**Evidence.** Removing `cost_usd=cost_usd` from the `OUTCOME_SUPERSEDED` return, or from the final
return of `BugsProvider.execute` (the escalated and failed outcomes), leaves the suite passing.
`BugProviderCostTest` has one case, on the merged outcome.

**Re-run condition.** `BugProviderCostTest` cases for a superseded outcome and for a failed or
escalated outcome, each asserting `outcome.cost_usd` equals the usage figure, that fail under either
removal.

### No test fails when findings-autofix or triage drop the cost from a failure outcome (clause 2)

**Tracked as #3808.**

**Criterion (verbatim).** Same as above.

**Evidence.** Removing `cost_usd=result.cost_usd` from the failed-attempt `ActionOutcome` in
`findings_autofix.py`, or `cost_usd=cost_usd` from the no-marker outcome in `triage.py`, leaves the
suite passing. The success and already-triaged paths are asserted. The triage unknown-category and
marker-not-written outcomes were read, not probed.

**Re-run condition.** A case in `FindingsAutofixCostTest` for a failed autofix, and cases in
`TriageProviderCostTest` for each triage failure outcome, asserting the cost is carried, that fail
under those removals.

### No test fails when the example file's migration sentence stops describing a migration (clause 5)

**Tracked as #3809.**

**Criterion (verbatim).** "`.specfuse/agent-policy.yml.example` declares the key with a comment
saying what it caps and how to move a token cap to it."

**Evidence.** Rewording "To migrate a token cap that was derived from dollars, set this to that
dollar figure…" to "To change a cap that was…" leaves the suite passing.
`ExampleFileTest.test_example_comment_mentions_migration` asserts only that the comment block
contains `max_tokens_per_run`.

**Re-run condition.** A test asserting the comment block contains the word `migrate` (or the dollar
figure instruction), that fails under that rewording.
