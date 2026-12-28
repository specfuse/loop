---
id: FEAT-LOOP-2026-0269/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
effort: medium
produces:
  - specfuse/monitor/sensitivity.py
  - specfuse/agent/providers/findings_diagnose.py
  - specfuse/agent/run.py
  - tests/test_security_sensitive_diagnosis.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T21:45:54.858682+00:00
duration_seconds: 44.5
cost_usd: 0.26265
input_tokens: 16
output_tokens: 6603
---

# T03 — automatic diagnosis off for a sensitive check unless `allow_diagnosis: true`

**Objective.** A sensitive finding is not diagnosed automatically, first time or after a reopen,
unless its check sets `allow_diagnosis: true`; a `rediagnose` label on it without that permission
gets one comment saying why, and no session runs.

**Context.** `FEAT-LOOP-2026-0269/T03`; `GATE-01.md` clause 4; PLAN.md decisions 4, 10, 15.
`specfuse/agent/providers/findings_diagnose.py`: `advertise` reads each finding's body and
comments, resolves the component (`component_for_finding`), keeps it only when
`component_diagnose_dial` is `auto`, then `REDIAGNOSE_LABEL` or `_needs_diagnosis`. Add the
sensitivity gate using T02's resolver in `specfuse/monitor/sensitivity.py`, extended with
"diagnosis allowed": true only when every matching sensitive check sets `allow_diagnosis: true`
(a YAML boolean, not the string). The `rediagnose` refusal (decision 15): a sensitive finding
carrying the label without permission is advertised whatever the dial, and `execute` posts one
comment (no `claude` invocation: `run_claude` not called) naming the check, that it is
security-sensitive, and that `allow_diagnosis: true` on the check or `/diagnose-issue` by a person
are the ways forward, then removes the label as the existing relabelled path does
(`--remove-label`). Report a skipped automatic diagnosis through an optional `report` callback as
T02 added to `FindingsAutofixProvider`, wired in `agent/run.py`. Test patterns:
`tests/test_agent_provider_findings_diagnose.py` (`_view_runner`, `_finding_issue`, `_snapshot`),
`tests/test_rediagnose_on_reopen.py`.

**Acceptance criteria.**

1. Red first: `tests/test_security_sensitive_diagnosis.py::AutoDiagnosisOffTest::test_sensitive_finding_not_advertised_under_auto`
   (new) fails on HEAD.
2. `AutoDiagnosisOffTest`: with `diagnose: auto`, a sensitive finding with no diagnosis, and one
   reopened after its diagnosis, are not advertised and are reported; with `allow_diagnosis: true`
   on the check both are advertised as today; two sensitive checks of the same type where one lacks
   `allow_diagnosis` keep it off; a non-sensitive finding is advertised exactly as today.
3. `RediagnoseRefusedTest`: a sensitive finding labelled `rediagnose` without permission, under
   `auto` and under `manual`, yields one item whose `execute` posts one comment containing
   `allow_diagnosis`, removes the label, calls no `claude`, and returns `STATUS_COMPLETED`; with
   permission and `auto`, today's re-diagnosis runs.
4. The test in criterion 1 passes, and so do, by name: `tests.test_security_sensitive_oracle`,
   `tests.test_security_sensitive_fix_path`, `tests.test_agent_provider_findings_diagnose`,
   `tests.test_rediagnose_on_reopen`, `tests.test_monitor_diagnose_auto_warning`.

**Do not touch.** `specfuse/monitor/diagnosis.py`, `diagnose_cli.py` and
`specfuse/agent/diagnose_invoke.py` (rendering, parsing and the prompt); the
`/diagnose-issue` skill; autofix (T02); lint of `allow_diagnosis` (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If the agent run's item accounting cannot complete an item with no session
(a test expects every finding-diagnose item to spend), block naming the test rather than invoking a
session for the refusal.
