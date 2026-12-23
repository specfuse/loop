<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0223, dollar-denominated run spend cap

## Gate 1

## Verdict

`met` (advisory). No probe or reading found the unmodified code contradicting a clause, and every
clause has a test class. Seven substitutions survive with correct code, recorded as five
follow-ups (`FOLLOW-UPS.md`).

## Measurements

Run in this close unless a line says otherwise. No git command was typed. Probe scripts and the
mutated copy lived under `$TMPDIR` (a copy of `specfuse/`, `tests/`, `plugins/` and `.specfuse/`
without `features/`); no source or test file in the checkout was edited. The only files this close
wrote are this retrospective, `FOLLOW-UPS.md`, `LEARNINGS-pending.md`, `GATE-01-CRITERIA.md`, the
unit's own `verdict:` line and four `changelog.d/` fragments.

carried forward: 0 criteria, re-measured: 20

The four "red first" criteria (T01#1, T02#1, T03#1, T04#1) were re-measured only for their passing
half; that the new test modules failed on the pre-change tree was not re-run, and they are recorded
`unverified` in `GATE-01-CRITERIA.md`.

### feature_oracle: PASS

`python3 -m unittest tests.test_cost_cap -v -b`: exit 0, `Ran 19 tests`, `OK`, no skips.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_cost_cap tests.test_cost_cap_providers tests.test_cost_cap_validation tests.test_cost_cap_proposals -b` | exit 0, `Ran 50 tests`, `OK` |
| the same four plus the named neighbours of T01–T04: `test_agent_budget`, `test_agent_run`, `test_policy_budgets_applied`, `test_agent_invoke_usage`, `test_agent_provider_bugs`, `test_agent_run_progress`, `test_agent_provider_feature`, `test_agent_provider_findings_diagnose`, `test_agent_provider_findings_autofix`, `test_agent_provider_triage`, `test_agent_provider_answers`, `test_autofix_run`, `test_autofix_invoke`, `test_feature_provider_drafting_dispatch`, `test_agent_policy_schema`, `test_agent_policy_queue`, `test_agent_policy_key_ownership`, `test_agent_policy_triage_dial`, `test_policy_review`, `test_scaffold_data_in_sync`, `test_policy_proposals`, `test_derive_agent_policy_skill`, `test_derive_agent_policy_review_mode`, `test_skills_vendored_in_sync` (all under `tests.`), `-b` | `Ran 286 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure"` over the four `tests/test_cost_cap*.py` modules | no output (grep exit 1): no `unittest.skip` survives in `tests/test_cost_cap.py`, `tests/test_cost_cap_providers.py`, `tests/test_cost_cap_validation.py` or `tests/test_cost_cap_proposals.py`. The only `skipped` in them is a fixture dict key in `test_cost_cap_providers.py` (`{"skipped": True}`), and the `-v` run of the four modules prints no `skip` |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-23 02:30 UTC (`GATE-01.md` `broad_run`,
`events.jsonl`) reports `ok: true` for every gate, `tests` in 673.9 s.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, the cap binds on dollars | `RunBudgetCostCapTest` (three items then `cap`; below the cap drains; no cap never stops), `PolicyCostCapTest` (policy key caps; float; absent, `0`, negative, bool and string are no cap), `FlagWinsTest`, `FlagValueRuleTest` | yes; one wiring gap |
| 2, reads `total_cost_usd` | `UsageCostTest`; `BugProviderCostTest`, `FeatureProviderCostTest`, `FindingsDiagnoseCostTest`, `FindingsAutofixCostTest`, `TriageProviderCostTest`, `AnswersProviderCostTest` (0.0, no session) | yes; four path gaps |
| 3, tokens unchanged | `TokenCapUnchangedTest` (token cap still stops; both caps, cost first; both caps, token first) | yes |
| 4, summary and budgets line | `SummaryCostTest` (summed cost and overshoot; `budgets:` line names `max_cost_usd` with `flag`, `policy`, `none`) | yes |
| 5, validation and migration | `CostOnlyPolicyValidTest`, `NeitherCapErrorTest`, `CostValueRuleTest`, `ExistingPoliciesUnchangedTest`, `ExampleFileTest` | yes; one wording gap |
| 6, proposal and review | `CostProposalTest`, `NoHistoryNoProposalTest`, `TokenProposalUnchangedTest`, `CostReviewEntryTest`, `SkillMentionsCostCapTest` (all four skill files) | yes; one rounding gap |

Every clause has at least one class, and no clause is contradicted by the code. Clause 4 names
`tests/test_agent_run.py` as well; its seven tests pass, but the dollar assertions live in
`SummaryCostTest`.

Read, not tested: after the gate's broad run on 2026-12-22 15:16 UTC, commit `3c2cfc99` added
`_positive_dollars` to `specfuse/agent/run.py` so `--max-cost-usd` refuses `nan`, `inf`, zero and
negatives. `FlagValueRuleTest` asserts it, and the 02:30 broad run covered the tree after it.

### Feature-level re-run

`resolve_max_cost_usd` was called on policy files carrying `.inf`, `.nan`, `1e400` and `7.5`:
the first three return `None` (the loader reads them as strings, and `_check_budgets` reports
`must be a number > 0`), `7.5` returns `7.5`. A cap that the policy file can express as infinite
therefore never silently disables the dollar cap while validating.

### Mutation probe

One text substitution each in the copy, then the four `test_cost_cap*` modules and
`tests.test_agent_run`. The first pass ran with bytecode caching on, and a same-length substitution
(`return 0.0` to `return 1.0`) left a stale `.pyc` that made later runs mis-report; every number
below is from the second pass, with `PYTHONDONTWRITEBYTECODE=1` and the caches cleared. One
substitution in that pass (`value > 0` to `value >= 0`) hit the `max_tokens` resolver instead of the
dollar one; it was re-aimed at `resolve_max_cost_usd` and is caught.

| Substitution | Result |
|---|---|
| `cost_spent >= max_cost` to `>` | caught |
| `record_cost` adds `=` instead of `+=` | caught |
| `record_cost` call in `run_agent` dropped | caught |
| summary cost fixed at `0.0` | caught |
| summary prints one decimal | caught |
| `budgets:` line source fixed at `policy` | caught |
| `max_cost_usd` not passed to `RunBudget` | caught |
| `_positive_dollars` accepts `nan`/`inf` | caught |
| `_positive_dollars` accepts `0` | caught |
| `--max-cost-usd` parsed as a plain `float` | caught |
| `main` does not pass `args.max_cost_usd` to `run_agent` | **survives** |
| `usage_cost_usd` reads the wrong key | caught |
| `usage_cost_usd(None)` returns `1.0` | caught |
| policy beats flag | caught |
| policy bool counts as a cap | caught |
| policy `0` counts as a cap (`value >= 0`) | caught |
| validation requires both caps | caught |
| neither-cap message names one key only | caught |
| validation accepts a bool, `0` or a string cost | caught (three probes) |
| proposal headroom 2 instead of 1.5; no headroom | caught (two probes) |
| proposal rounded to one decimal | **survives** |
| proposal floor `0.01` dropped | caught |
| evidence loses the headroom or the attempt count | caught (two probes) |
| cost proposal dropped; proposed with no passing history | caught (two probes) |
| review kind `converted`; review key map entry dropped | caught (two probes) |
| bugs: cost dropped on the merged outcome | caught |
| bugs: cost dropped on the superseded outcome | **survives** |
| bugs: cost dropped on the final (non-merged) outcome | **survives** |
| feature, findings-diagnose (both returns), findings-autofix success, `autofix_run` (result and invoke), triage already-triaged and triage success: cost dropped | caught (eight probes) |
| findings-autofix failure outcome: cost dropped | **survives** |
| triage no-marker outcome: cost dropped | **survives** |
| example key commented out | caught |
| example sentence "To migrate a token cap that was" reworded | **survives** |
| the key name removed from each of the four `derive-agent-policy` files | caught (four probes) |

The unmodified code behaves as each surviving clause words it (read in the diff and, for the
`main` wiring, in `specfuse/agent/run.py`). The two triage paths other than no-marker (unknown
category, marker not written) were read, not probed.

## What the loop did NOT verify

- A real `specfuse-agent` run stopping on the dollar cap with real sessions. Every test drives
  stub providers or stub `claude` envelopes; nothing compared the summary's `cost spent:` figure
  with sessions' own `total_cost_usd` values. This is the `PLAN.md` post-merge checklist.
- `/derive-agent-policy` review mode on this repository and on the consumer from #3730, and moving
  their budgets to the dollar cap (`PLAN.md` post-merge checklist). This repository's own
  `.specfuse/agent-policy.yml` was not changed.
- The envelope's `total_cost_usd` as a real `claude` CLI prints it. `invoke._parse_envelope`
  stored `cost_usd` before this feature and no test here ran a real session.
- `--max-cost-usd` from the command line through `main()` to `run_agent` (surviving probe above):
  the parser and `run_agent(max_cost_usd=...)` are tested, the line joining them is not.
- That a dollar cap derived from the proposal stops a run where the old token cap stopped it
  early (#3730's symptom). The proposal's value is checked against a fixture, not against a
  consumer's history.
- The wording of the skill text beyond its key names and the "Migration from a token cap" heading
  was read, not asserted.
- Daily or cross-run cost accounting (#3646): out of scope in `PLAN.md`.
- The "red first" half of the four new modules (see Measurements).

## Consumer-visible contract changes

All additions or relaxations; one changelog fragment each, citing #3730 and tracing to
FEAT-LOOP-2026-0223.

1. `budgets.max_cost_usd_per_run` in `agent-policy.yml` and the `specfuse-agent run --max-cost-usd`
   flag (the flag wins over the policy; it refuses `nan`, `inf`, zero and negatives), with the
   `budgets:` line naming `max_cost_usd` and its source.
2. The `cost spent: $X.XX` line in the run summary, with `RunSummary.cost_spent_usd` and
   `ActionOutcome.cost_usd`.
3. `validate_agent_policy` accepts a policy declaring either cap: `max_tokens_per_run` is no longer
   required when `max_cost_usd_per_run` is present, and the error for neither names both keys.
4. The `derive-agent-policy` proposal for `max_cost_usd_per_run` and the matching
   `review_agent_policy` entry (kind `measured`).

The operator delegated every decision to the drafter (`PLAN.md`, Decisions). No separate
acknowledgment of this final list is recorded.

**Upgrade effect to read before release.** No existing policy changes behaviour: the key is absent
from every policy today, and absent means no dollar cap. A policy that declared neither cap used to
be reported as missing `max_tokens_per_run`; it now gets one error naming both keys.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` per unit from `events.jsonl`; planned figures are the
`planned_cost_usd` on each `task_completed` event.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 4.50 | 0.39 | 1 |
| T02 | 3.50 | 0.41 | 1 |
| T03 | 3.00 | 0.19 | 1 |
| T04 | 3.50 | 0.34 | 1 |
| G1-CLOSE | 5.00 | not yet recorded | 1 |
| **Total** | **19.50** | **1.32 before the close and judge** | |

The four implementation units used 1.32 of 14.50 planned (9%), 261 seconds of agent time between
them. The gate budget is 26.00. `PLAN.md` frontmatter says `planned_cost_usd: 19.00` while the unit
plans and the arm-time baseline sum to 19.50; the 0.50 difference is the plan's own, not spend.
Broad runs cost no model tokens.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests` (with `coverage` skipped) | 2 | 2026-12-22 14:05 UTC: 7 failures after 1289 s, the driver-source walk escaping the gate `TMPDIR` (#3803, fixed on main, tree re-based). 14:58 UTC: 1 failure after 1505 s, a test symlink the Claude Code sandbox quarantined under `.git/specfuse-tmp`; the same tree passed at 15:16 UTC (965 s) |
| `judge_editing_terminal` | 1 | T01 and T03 both produce `specfuse/loop/agent_policy.py`; the close was held until the operator recorded `judge_edit_acknowledged` |

Neither is a defect in the feature's code. The broad run was repeated at 02:30 UTC the next
morning on the tree that includes `3c2cfc99` and the operator's acknowledgment, and was clean.
