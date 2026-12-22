### T01#1

- **criterion:** Red first: `tests/test_cost_cap.py` (new) is written before the code, and
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T01#2

- **criterion:** `UsageCostTest`: `usage_cost_usd` of a `run_claude` result whose envelope carries
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T01#3

- **criterion:** `RunBudgetCostCapTest` and `PolicyCostCapTest` (clause 1): with the cap at 5 and items costing
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T01#4

- **criterion:** `TokenCapUnchangedTest` (clause 3): the existing token cap still stops a run on the four-field
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T01#5

- **criterion:** `SummaryCostTest` (clause 4): `RunSummary.cost_spent_usd` equals the summed costs (including an
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T01#6

- **criterion:** `python3 -m unittest tests.test_cost_cap -b` passes, and so do the modules this change can
- **state:** `unverified`
- **covers:** specfuse/agent/invoke.py, specfuse/agent/budget.py, specfuse/agent/run.py, specfuse/agent/providers/bugs.py, specfuse/loop/agent_policy.py, tests/test_cost_cap.py

### T02#1

- **criterion:** Red first: `tests/test_cost_cap_providers.py` (new) fails on HEAD. It has one test class per
- **state:** `unverified`
- **covers:** specfuse/agent/providers/feature.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/triage.py, specfuse/monitor/autofix_run.py, tests/test_cost_cap_providers.py

### T02#2

- **criterion:** For each of feature, findings-diagnose, findings-autofix and triage, a stub session whose
- **state:** `unverified`
- **covers:** specfuse/agent/providers/feature.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/triage.py, specfuse/monitor/autofix_run.py, tests/test_cost_cap_providers.py

### T02#3

- **criterion:** A stub session with no `total_cost_usd` yields `cost_usd == 0.0`; the answers provider's
- **state:** `unverified`
- **covers:** specfuse/agent/providers/feature.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/triage.py, specfuse/monitor/autofix_run.py, tests/test_cost_cap_providers.py

### T02#4

- **criterion:** `python3 -m unittest tests.test_cost_cap_providers tests.test_cost_cap -b` passes, and so do,
- **state:** `unverified`
- **covers:** specfuse/agent/providers/feature.py, specfuse/agent/providers/findings_diagnose.py, specfuse/agent/providers/findings_autofix.py, specfuse/agent/providers/triage.py, specfuse/monitor/autofix_run.py, tests/test_cost_cap_providers.py

### T03#1

- **criterion:** Red first: `tests/test_cost_cap_validation.py` (new) fails on HEAD. Classes:
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, .specfuse/agent-policy.yml.example, tests/test_cost_cap_validation.py

### T03#2

- **criterion:** `CostOnlyPolicyValidTest`: budgets with `max_cost_usd_per_run: 7.5`, `max_open_prs` and
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, .specfuse/agent-policy.yml.example, tests/test_cost_cap_validation.py

### T03#3

- **criterion:** `CostValueRuleTest`: `"5"`, `0`, `-1`, `0.0` and `true` each yield an `ERROR:` naming
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, .specfuse/agent-policy.yml.example, tests/test_cost_cap_validation.py

### T03#4

- **criterion:** `ExistingPoliciesUnchangedTest`: this repository's `.specfuse/agent-policy.yml` and the example
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, .specfuse/agent-policy.yml.example, tests/test_cost_cap_validation.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_cost_cap_validation tests.test_cost_cap -b` passes, and so do,
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, .specfuse/agent-policy.yml.example, tests/test_cost_cap_validation.py

### T04#1

- **criterion:** Red first: `tests/test_cost_cap_proposals.py` (new) fails on HEAD. Classes:
- **state:** `unverified`
- **covers:** specfuse/loop/policy_proposals.py, specfuse/loop/policy_review.py, plugins/specfuse/skills/derive-agent-policy/SKILL.md, plugins/specfuse/skills/derive-agent-policy/PROMPT.md, .specfuse/skills/derive-agent-policy/SKILL.md, .specfuse/skills/derive-agent-policy/PROMPT.md, tests/test_cost_cap_proposals.py

### T04#2

- **criterion:** `CostProposalTest`: over a fixture history whose passing implementation p90 is $3.60 from 12
- **state:** `unverified`
- **covers:** specfuse/loop/policy_proposals.py, specfuse/loop/policy_review.py, plugins/specfuse/skills/derive-agent-policy/SKILL.md, plugins/specfuse/skills/derive-agent-policy/PROMPT.md, .specfuse/skills/derive-agent-policy/SKILL.md, .specfuse/skills/derive-agent-policy/PROMPT.md, tests/test_cost_cap_proposals.py

### T04#3

- **criterion:** `TokenProposalUnchangedTest`: the `max_tokens_per_run` proposal over the same fixture is the
- **state:** `unverified`
- **covers:** specfuse/loop/policy_proposals.py, specfuse/loop/policy_review.py, plugins/specfuse/skills/derive-agent-policy/SKILL.md, plugins/specfuse/skills/derive-agent-policy/PROMPT.md, .specfuse/skills/derive-agent-policy/SKILL.md, .specfuse/skills/derive-agent-policy/PROMPT.md, tests/test_cost_cap_proposals.py

### T04#4

- **criterion:** `CostReviewEntryTest`: `review_agent_policy` returns a `budgets.max_cost_usd_per_run` entry
- **state:** `unverified`
- **covers:** specfuse/loop/policy_proposals.py, specfuse/loop/policy_review.py, plugins/specfuse/skills/derive-agent-policy/SKILL.md, plugins/specfuse/skills/derive-agent-policy/PROMPT.md, .specfuse/skills/derive-agent-policy/SKILL.md, .specfuse/skills/derive-agent-policy/PROMPT.md, tests/test_cost_cap_proposals.py

### T04#5

- **criterion:** `python3 -m unittest tests.test_cost_cap_proposals tests.test_cost_cap -b` passes, and so do,
- **state:** `unverified`
- **covers:** specfuse/loop/policy_proposals.py, specfuse/loop/policy_review.py, plugins/specfuse/skills/derive-agent-policy/SKILL.md, plugins/specfuse/skills/derive-agent-policy/PROMPT.md, .specfuse/skills/derive-agent-policy/SKILL.md, .specfuse/skills/derive-agent-policy/PROMPT.md, tests/test_cost_cap_proposals.py
