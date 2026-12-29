---
id: FEAT-LOOP-2026-0269/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.50
effort: high
produces:
  - specfuse/monitor/sensitivity.py
  - specfuse/monitor/artifact.py
  - specfuse/monitor/issues.py
  - specfuse/monitor/cli.py
  - specfuse/monitor/autofix_run.py
  - specfuse/loop/lint_monitoring.py
  - tests/test_security_sensitive_oracle.py
  - tests/test_lint_monitoring_sensitivity.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T21:42:21.920111+00:00
duration_seconds: 132.444
cost_usd: 0.743634
input_tokens: 50
output_tokens: 18635
---

# T01 — walking skeleton: a sensitive check files a minimal, labelled issue

**Objective.** Wire the thinnest path end to end so the gate's oracle,
`tests/test_security_sensitive_oracle.py`, exists and passes: `sensitivity: security` lints, a
finding from such a check is filed through `cli.run_cycle` with a minimal title and body, the
`security` label and the sensitivity marker; `run_autofix` declines it; a `PUBLIC` repository is
refused. Tracer bullet: config-side resolution, the agent providers (T02, T03), fail-closed
visibility, `allow_public_repo`, `report_fields`, the required label (T04) and docs (T05) may be
absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0269/T01`; `GATE-01.md` clauses 1, 2 (without `report_fields`), 5 (the
label on create) and 6 (the `PUBLIC` case); PLAN.md decisions 1, 2, 5, 6, 8, 9, 10, 14. New module
`specfuse/monitor/sensitivity.py`: the value `SECURITY = "security"`, the marker
`<!-- specfuse:finding-sensitivity=security -->`, `is_security_sensitive(body)`, and
`SECURITY_LABEL = "security"` (or put the label beside `FINDING_LABEL` in `issues.py` and import
it). `FailureArtifact` (`artifact.py`) gains optional fields outside the fingerprint
(`fingerprint.fingerprint_artifact` reads four named fields, so new fields do not move it): the
sensitivity and the check's position. `cli.run_cycle` iterates `component.get("checks")`; stamp each
artifact `_process_check` returns with the check's `sensitivity` and `checks[<i>]` via
`dataclasses.replace` (`redact_artifact` already uses `replace`, so the fields survive). Rendering:
`issues._render_title` and `_render_body` (around lines 269–345) branch on the artifact's
sensitivity per decision 9; the non-sensitive branch must stay byte-identical. Labels:
`record_finding`'s create path builds `[FINDING_LABEL, component:*, check:*]` through
`ensure_label`; append `security`. Visibility: in `run_cycle`, before `record_finding` for a
sensitive artifact, call `gh_runner(["gh", "repo", "view", repo, "--json", "visibility"],
check=False)` once per run; on `PUBLIC` skip filing and append a summary line naming the component
and `checks[<i>]`. `_describe` drops `observed=` for a sensitive artifact. Autofix:
`autofix_run.run_autofix` already reads the issue body; return
`AutofixRunResult(decision=DECLINE, reason="security_sensitive", outcome=None)` when
`is_security_sensitive(body)`, before `decide`. Lint: `_check_checks` in
`specfuse/loop/lint_monitoring.py` runs per check before the type branches; add the `sensitivity`
check there (any type). Test patterns: `_register_fake_module`, `_stub_resolver`, `_CliTestCase`
in `tests/test_monitor_cli.py` (a fake provider module whose invariant adapter yields an artifact
with a row in `observed_text`, a `fingerprint_by` value in `failure_signature`, and a context);
`FakeRunner`, `_diagnosis_comment`, `_make_invoker` in `tests/test_autofix_run.py`.

**Acceptance criteria.**

1. Red first: `tests/test_security_sensitive_oracle.py::SensitiveFindingEndToEndTest::test_filed_issue_is_minimal_labelled_and_not_fixed`
   and `tests/test_lint_monitoring_sensitivity.py::SensitivityKeyTest::test_unknown_value_names_allowed_set`
   (both new) fail on HEAD.
2. `SensitiveFindingEndToEndTest` writes a `monitoring.yml` with a sensitive invariant check, asserts
   `validate_monitoring` returns `[]`, runs `run_cycle` with a fake `gh` answering `PRIVATE`, and
   asserts: one `gh issue create` whose title and body contain none of the row text, the signature
   value or any context value, and whose body names the component, check type, `checks[0]`, the
   fingerprint and the marker; `--label security` among its labels; `run_autofix` over that body
   with `autofix: "on"` and a firing diagnosis returns `DECLINE` / `security_sensitive` and never
   calls the invoker. A second test answers `PUBLIC`: no `gh issue create`, a summary line naming
   the check.
3. `SensitivityKeyTest`: `sensitivity: security` lints clean on an invariant and a `dlq` check;
   `sensitivity: secret` and `sensitivity: 1` are each one finding naming `['security']`;
   `.specfuse/monitoring.yml.example` still lints clean. A non-sensitive finding's title and body
   equal HEAD's rendering for the same artifact.
4. The tests in criterion 1 pass, and so do, by name: `tests.test_monitor_cli`,
   `tests.test_lint_monitoring`, `tests.test_autofix_run`, `tests.test_artifact_redaction`,
   `tests.test_failure_artifact_model`, `tests.test_fingerprint`, `tests.test_monitor_title_cap`.

**Do not touch.** `autofix.decide`, the agent providers and `bugs.py` (T02, T03); `labels.py`,
`report_fields`, `allow_*` keys (T04); docs and examples (T05); the adapters under
`specfuse/monitor/providers/`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If an existing test pins the exact `record_finding` label list or the body
layout of a non-sensitive finding and fails, the non-sensitive path changed: fix the change, never
the test. If no way exists to stamp the check's settings without changing the fingerprint, block
naming the field.
