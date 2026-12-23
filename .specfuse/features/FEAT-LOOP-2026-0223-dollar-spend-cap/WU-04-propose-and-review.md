---
id: FEAT-LOOP-2026-0223/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/policy_proposals.py
  - specfuse/loop/policy_review.py
  - plugins/specfuse/skills/derive-agent-policy/SKILL.md
  - plugins/specfuse/skills/derive-agent-policy/PROMPT.md
  - .specfuse/skills/derive-agent-policy/SKILL.md
  - .specfuse/skills/derive-agent-policy/PROMPT.md
  - tests/test_cost_cap_proposals.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T13:41:15.056042+00:00
duration_seconds: 68.873
cost_usd: 0.337917
input_tokens: 26
output_tokens: 9308
---

# T04 — derive-agent-policy proposes and reviews the dollar cap

**Objective.** `propose_policy_defaults` proposes `max_cost_usd_per_run` from the repository's own
history, `review_agent_policy` reviews it, and the `derive-agent-policy` skill offers it with the
migration path from a token cap.

**Context.** `FEAT-LOOP-2026-0223/T04`; `GATE-01.md` clause 6; PLAN.md decision 6. In
`specfuse/loop/policy_proposals.py`, `_propose_max_tokens_per_run(stats)` reads
`stats["by_type"]["implementation"]` (`p90`, `passing_costs`) and converts with
`_ASSUMED_TOKENS_PER_USD` and `_TOKEN_BUDGET_HEADROOM`. Add `_propose_max_cost_usd_per_run(stats)`
from the same bucket: `round(p90 * _TOKEN_BUDGET_HEADROOM, 2)` (use the same 1.5 headroom; a new
name for it is fine if it reads better), floored at `0.01`, evidence naming the p90, the attempt
count and the headroom, and no conversion rate. Register it in `propose_policy_defaults` under the
key `max_cost_usd_per_run`. In `specfuse/loop/policy_review.py`, add
`("budgets.max_cost_usd_per_run", ("budgets", "max_cost_usd_per_run"), "example", "measured")` to
`_IN_SCOPE_KEYS` and its entry to `_PROPOSAL_KEYS`; update the module and function docstrings
that count "four in-scope keys". In the skill, `plugins/specfuse/skills/derive-agent-policy/` is
canonical: edit `SKILL.md` and `PROMPT.md` there (every list of in-scope budget fields, the
drafted `budgets:` block, the evidence lines, the review-mode kind lists), say that
`max_cost_usd_per_run` is the recommended cap and `max_tokens_per_run` an optional backstop, and
then run `bash scripts/sync-scaffold.sh` so `.specfuse/skills/derive-agent-policy/` matches
(`tests/test_skills_vendored_in_sync.py`).

**Acceptance criteria.**

1. Red first: `tests/test_cost_cap_proposals.py` (new) fails on HEAD. Classes:
   `CostProposalTest`, `NoHistoryNoProposalTest`, `TokenProposalUnchangedTest`,
   `CostReviewEntryTest`, `SkillMentionsCostCapTest`.
2. `CostProposalTest`: over a fixture history whose passing implementation p90 is $3.60 from 12
   attempts, the proposal is `{"value": 5.4, ...}` and its evidence contains `$3.60`, `12` and
   `1.5`; over a p90 of $0.001 the value is `0.01`; `NoHistoryNoProposalTest`: no `events.jsonl`, or none with passing implementation attempts,
   yields no `max_cost_usd_per_run` key.
3. `TokenProposalUnchangedTest`: the `max_tokens_per_run` proposal over the same fixture is the
   same value and evidence as on HEAD.
4. `CostReviewEntryTest`: `review_agent_policy` returns a `budgets.max_cost_usd_per_run` entry
   with `kind` `measured` when a proposal exists, classified against the example file's value
   (`differs_from_baseline` for a policy value that differs; `absent_from_file` for a policy
   without the key); `SkillMentionsCostCapTest`: both `SKILL.md` and `PROMPT.md` (canonical and vendored) name
   `max_cost_usd_per_run`, and `SKILL.md` names the migration from `max_tokens_per_run`.
5. `python3 -m unittest tests.test_cost_cap_proposals tests.test_cost_cap -b` passes, and so do,
   by name: `tests.test_policy_proposals`, `tests.test_policy_review`,
   `tests.test_derive_agent_policy_skill`, `tests.test_derive_agent_policy_review_mode`,
   `tests.test_agent_policy_key_ownership`, `tests.test_skills_vendored_in_sync`.

**Do not touch.** `specfuse/agent/` (T01, T02); `agent_policy.py` and the example file (T03);
`_propose_max_tokens_per_run`'s value and evidence.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If an existing test asserts the review returns exactly four keys, update
it to five and say so in the RESULT; if a skill test pins prose that the new key contradicts,
block and name it.
