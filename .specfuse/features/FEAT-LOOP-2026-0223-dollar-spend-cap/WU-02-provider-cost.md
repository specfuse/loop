---
id: FEAT-LOOP-2026-0223/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/agent/providers/feature.py
  - specfuse/agent/providers/findings_diagnose.py
  - specfuse/agent/providers/findings_autofix.py
  - specfuse/agent/providers/triage.py
  - specfuse/monitor/autofix_run.py
  - tests/test_cost_cap_providers.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T13:39:11.842888+00:00
duration_seconds: 76.707
cost_usd: 0.408726
input_tokens: 36
output_tokens: 9726
---

# T02 — every provider that runs a session reports its cost

**Objective.** The feature, findings-diagnose, findings-autofix and triage providers report each
session's `total_cost_usd` as `ActionOutcome.cost_usd`, so the dollar cap counts every item kind,
not only bugs.

**Context.** `FEAT-LOOP-2026-0223/T02`; `GATE-01.md` clause 2; PLAN.md decision 3. T01 added
`ActionOutcome.cost_usd` and `specfuse.agent.invoke.usage_cost_usd`. Sites that report `spend`
today: `feature.py` (`spend=usage_spend(invoked.usage)`), `findings_diagnose.py` (the `spend`
local used in two outcomes), `triage.py` (the `spend` local used in five outcomes),
`findings_autofix.py` (`spend=result.spend` from `AutofixRunResult`), and
`specfuse/monitor/autofix_run.py` (`_invoke_and_classify` returns `(outcome, spend)`;
`AutofixRunResult` carries `spend`). Add `cost_usd` beside `spend` at each, from the same usage;
in `autofix_run.py` add `cost_usd: float = 0.0` to `AutofixRunResult` and return it from
`_invoke_and_classify` without changing what `spend` holds. `answers.py` runs no session and keeps
the default.

**Acceptance criteria.**

1. Red first: `tests/test_cost_cap_providers.py` (new) fails on HEAD. It has one test class per
   provider: `FeatureProviderCostTest`, `FindingsDiagnoseCostTest`, `FindingsAutofixCostTest`,
   `TriageProviderCostTest`, and `AnswersProviderCostTest`.
2. For each of feature, findings-diagnose, findings-autofix and triage, a stub session whose
   envelope carries `total_cost_usd: 0.37` yields an `ActionOutcome` with `cost_usd == 0.37` on
   every outcome path that reports a non-zero `spend` (for triage: at least the classified and the
   already-triaged paths), and `spend` is unchanged from before.
3. A stub session with no `total_cost_usd` yields `cost_usd == 0.0`; the answers provider's
   outcome has `cost_usd == 0.0`.
4. `python3 -m unittest tests.test_cost_cap_providers tests.test_cost_cap -b` passes, and so do,
   by name: `tests.test_agent_provider_feature`, `tests.test_agent_provider_findings_diagnose`,
   `tests.test_agent_provider_findings_autofix`, `tests.test_agent_provider_triage`,
   `tests.test_agent_provider_answers`, `tests.test_autofix_run`, `tests.test_autofix_invoke`,
   `tests.test_feature_provider_drafting_dispatch`.

**Do not touch.** `run.py`, `budget.py`, `invoke.py`, `bugs.py` (T01); policy files and tooling
(T03, T04); what `spend` counts.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If a provider's outcome path cannot see the session's usage (the usage is
dropped before the outcome is built), block and name the path rather than reporting `0.0` there.
