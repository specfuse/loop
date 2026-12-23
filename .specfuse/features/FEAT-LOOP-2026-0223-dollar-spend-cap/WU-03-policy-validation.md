---
id: FEAT-LOOP-2026-0223/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/agent_policy.py
  - .specfuse/agent-policy.yml.example
  - tests/test_cost_cap_validation.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T13:40:29.056408+00:00
duration_seconds: 45.419
cost_usd: 0.187988
input_tokens: 18
output_tokens: 4912
---

# T03 — the policy validates a dollar cap, and either cap satisfies the budget requirement

**Objective.** `validate_agent_policy` accepts `budgets.max_cost_usd_per_run` as a number > 0,
accepts a policy that declares it instead of `max_tokens_per_run`, and the example policy shows it
with the migration path.

**Context.** `FEAT-LOOP-2026-0223/T03`; `GATE-01.md` clause 5; PLAN.md decision 2. Surfaces in
`specfuse/loop/agent_policy.py`: `_REQUIRED_BUDGET_FIELDS` and the loop over it in the budgets
check (`ERROR: missing 'budgets.<field>' key`, `ERROR: 'budgets.<field>' must be an int > 0`).
`max_open_prs` and `max_items_per_day` stay required as they are. `max_tokens_per_run` becomes
required only when `max_cost_usd_per_run` is absent; when both are absent the single error names
both keys. `max_cost_usd_per_run`, when present, must be an int or float > 0 and not a bool; when
`max_tokens_per_run` is present it keeps its int > 0 rule. `.specfuse/agent-policy.yml.example`
gains `max_cost_usd_per_run` in its `budgets:` block with a comment: US dollars per run, summed
from each session's `total_cost_usd`, checked between items; either cap stops the run; to migrate a
token cap derived from dollars, set this to that dollar figure and drop or raise the token cap.
Keep the example's value consistent with its token figure's intent (a round dollar figure such as
`10.00`). Check whether `scripts/sync-scaffold.sh` vendors the example into
`specfuse/loop/data/`; if it does, run it so the packaged copy matches.

**Acceptance criteria.**

1. Red first: `tests/test_cost_cap_validation.py` (new) fails on HEAD. Classes:
   `CostOnlyPolicyValidTest`, `NeitherCapErrorTest`, `CostValueRuleTest`,
   `ExistingPoliciesUnchangedTest`, `ExampleFileTest`.
2. `CostOnlyPolicyValidTest`: budgets with `max_cost_usd_per_run: 7.5`, `max_open_prs` and
   `max_items_per_day` and no `max_tokens_per_run` yield no budgets finding; `NeitherCapErrorTest`: budgets with neither cap yield exactly one `ERROR:` about the missing cap,
   and its text names both `max_tokens_per_run` and `max_cost_usd_per_run`.
3. `CostValueRuleTest`: `"5"`, `0`, `-1`, `0.0` and `true` each yield an `ERROR:` naming
   `budgets.max_cost_usd_per_run`; `5` and `0.25` yield none.
4. `ExistingPoliciesUnchangedTest`: this repository's `.specfuse/agent-policy.yml` and the example
   file validate with no finding, and a token-only policy with `max_tokens_per_run: 0` still yields
   the same `must be an int > 0` error as on HEAD; `ExampleFileTest`: the example's `budgets.max_cost_usd_per_run` parses as a number > 0 and its
   comment mentions `max_tokens_per_run` (the migration line).
5. `python3 -m unittest tests.test_cost_cap_validation tests.test_cost_cap -b` passes, and so do,
   by name: `tests.test_agent_policy_schema`, `tests.test_agent_policy_queue`,
   `tests.test_agent_policy_key_ownership`, `tests.test_agent_policy_triage_dial`,
   `tests.test_policy_budgets_applied`, `tests.test_policy_review`,
   `tests.test_scaffold_data_in_sync`.

**Do not touch.** `specfuse/agent/` (T01, T02); `policy_proposals.py`, `policy_review.py` and the
`derive-agent-policy` skill (T04); this repository's own `.specfuse/agent-policy.yml`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If `tests.test_policy_review` compares the example file's keys against a
fixed set that the new key breaks, update that set only if T04 would add the same key anyway;
otherwise block and name the test.
