---
id: FEAT-LOOP-2026-0269/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
effort: high
produces:
  - specfuse/monitor/sensitivity.py
  - specfuse/monitor/autofix.py
  - specfuse/monitor/autofix_run.py
  - specfuse/agent/providers/findings_autofix.py
  - specfuse/agent/providers/bugs.py
  - specfuse/agent/run.py
  - tests/test_security_sensitive_fix_path.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T21:44:34.624773+00:00
duration_seconds: 80.003
cost_usd: 0.474912
input_tokens: 26
output_tokens: 12181
---

# T02 — autofix and automatic merge refused for a sensitive check, and the refusal reported

**Objective.** A sensitive finding is never fixed or merged automatically, whatever the component's
`autofix` dial, whether its issue carries the marker or only the config says the check is
sensitive, and every refusal is a reported line naming the issue, the check and the reason.

**Context.** `FEAT-LOOP-2026-0269/T02`; `GATE-01.md` clause 3; PLAN.md decisions 3, 10, 11. T01's
stub declines in `autofix_run.run_autofix` on the body marker only; replace it with the real rule.
`specfuse/monitor/autofix.py`: `decide` reads the dial in `_read_dial` then `_decide_for_diagnosis`;
add `REASON_SECURITY_SENSITIVE = "security_sensitive"` and a `sensitive: bool = False` keyword
checked before the dial. `run_autofix` passes `is_security_sensitive(body)` or the config
resolution. Add to `specfuse/monitor/sensitivity.py` a resolver from (monitoring config, component,
check type) to the matching checks (the body's `**Component:**` and `**Check type:**` lines;
`agent/monitoring_read.component_for_finding` reads the first), sensitive when any match is; an
unreadable config or body resolves to sensitive only when the marker is present (a finding with
neither stays as today). `specfuse/agent/providers/findings_autofix.py` `advertise` skips a
sensitive finding and reports it; it has no `report` today: add an optional
`report: Callable[[str], None]` as `BugsProvider.__init__` does (`bugs.py` ~line 840) and pass the
agent run's reporter in `specfuse/agent/run.py` (provider construction ~line 1459). Bug lane:
`BugsProvider.advertise` (`bugs.py` ~line 892) skips an issue whose labels include `FINDING_LABEL`
and `security`, reported like the skip-label line. `bug_lane_run.py` and `specfuse/loop/` modules
stay untouched. Test patterns: `tests/test_autofix_predicate.py`, `tests/test_autofix_run.py`,
`tests/test_agent_provider_findings_autofix.py`, `tests/test_bug_lane_skip_labels.py`.

**Acceptance criteria.**

1. Red first: `tests/test_security_sensitive_fix_path.py::AutofixRefusedTest::test_dial_on_declines_when_config_marks_check_sensitive`
   (new) fails on HEAD: an issue body without the marker, a config whose matching check has
   `sensitivity: security`, `autofix: "on"` and a firing diagnosis.
2. `AutofixRefusedTest`: `decide(..., sensitive=True)` returns `DECLINE` / `security_sensitive`
   with the dial `on` and `off`; `run_autofix` declines on the marker alone and on the config alone,
   records no attempt (`record_attempt` not called) and never calls the invoker; a non-sensitive
   finding still fires exactly as `tests.test_autofix_run` expects.
3. `ProviderRefusalReportedTest`: `FindingsAutofixProvider.advertise` returns no item for a
   sensitive finding and its `report` receives one line naming the issue number, `checks[<i>]` or
   the check type, and `security_sensitive`. `BugLaneRefusedTest`: `BugsProvider.advertise` returns
   no item for a `bug`-triaged issue labelled `monitoring-finding` and `security`, reports why, and
   still advertises a `bug` issue labelled `security` alone.
4. The test in criterion 1 passes, and so do, by name: `tests.test_security_sensitive_oracle`,
   `tests.test_autofix_predicate`, `tests.test_autofix_run`,
   `tests.test_agent_provider_findings_autofix`, `tests.test_bug_lane_skip_labels`,
   `tests.test_agent_findings_seam`.

**Do not touch.** The autofix constants (`CONFIDENCE_THRESHOLD`, the cap, the one-try rule);
`specfuse/loop/bug_lane*.py`; diagnosis (T03); the label registry and filing (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If wiring `report` into `agent/run.py` changes a provider tuple a test pins,
update that construction only and say so; if the bug lane can reach a merge on a finding issue by a
path `BugsProvider.advertise` does not gate, block naming the path.
