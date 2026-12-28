---
id: FEAT-LOOP-2026-0269/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
effort: high
produces:
  - specfuse/monitor/issues.py
  - specfuse/monitor/cli.py
  - specfuse/loop/lint_monitoring.py
  - specfuse/loop/labels.py
  - tests/test_security_sensitive_filing.py
  - tests/test_lint_monitoring_sensitivity.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T21:46:39.586519+00:00
duration_seconds: 116.034
cost_usd: 0.635464
input_tokens: 48
output_tokens: 16689
---

# T04 — the required `security` label, `report_fields`, public-repository refusal, and the companion keys' lint

**Objective.** Finish the filing side: the `security` label is required and kept on updates,
`report_fields` lets named context entries through redaction, an unreadable visibility refuses
like a public one, `allow_public_repo: true` overrides, and `monitor-lint` validates the three
companion keys.

**Context.** `FEAT-LOOP-2026-0269/T04`; `GATE-01.md` clauses 2 (`report_fields`), 5, 6 and 7;
PLAN.md decisions 2, 5, 6, 12, 13. Label: `record_finding` (`issues.py` ~line 534) catches a
failing `ensure_label` and files without the label (#3656); for `security` let the error propagate
so `run_cycle`'s filing-error isolation (#3579, `FILING_HOLD_LIMIT`) handles it. On the update and
reopen paths, add `--add-label security` to the `gh issue edit` that rewrites the body. Register the
label in `specfuse/loop/labels.py` `LABEL_REGISTRY` (see `tests/test_label_registry_covers_consumers.py`
and `tests/test_label_description_length.py`). `report_fields`: stamp the check's list on the
artifact in `run_cycle` as T01 stamped the sensitivity; `_render_body` renders only those context
keys, after `redact_artifact`. Visibility (T01 handles `PUBLIC` only): a non-zero exit, unparseable
JSON or a missing field refuses with a cause naming the read failure; `allow_public_repo: true`
skips the read for that check; any refusal makes `run_cycle` return 1 without holding the
watermark (decision 13). Lint, in `_check_checks` beside T01's `sensitivity` rule: each of
`report_fields`, `allow_diagnosis`, `allow_public_repo` without `sensitivity: security` is a
finding; `report_fields` a list of non-empty strings; the other two `bool` (the `_miniyaml` parse
of `true`/`false`). Test patterns: `tests/test_monitor_cli.py`, `tests/test_monitor_component_label.py`,
`tests/test_monitor_label_drop_line.py` (the non-fatal label behaviour the other labels keep).

**Acceptance criteria.**

1. Red first: `tests/test_security_sensitive_filing.py::PublicRepoRefusedTest::test_unreadable_visibility_refuses`
   (new) fails on HEAD.
2. `PublicRepoRefusedTest`: a `gh repo view` exiting non-zero, or printing unparseable JSON, files
   nothing and prints a line naming the component, `checks[<i>]` and the cause; `run_cycle` returns
   1 and the watermark advances; `allow_public_repo: true` with `PUBLIC` files the finding; a run
   whose only findings are non-sensitive makes no `gh repo view` call.
3. `SecurityLabelTest`: an `ensure_label("security")` failure files nothing for that finding and is
   reported as a filing error, while a failing `component:*` label still files; an update and a
   reopen of an existing sensitive issue carry `--add-label security` in the body edit; `security`
   is in `LABEL_REGISTRY`. `ReportFieldsTest`: with `report_fields: [Operation]` the body has the
   `Operation` entry (a secret-shaped value in it is redacted) and no other context entry.
4. `tests/test_lint_monitoring_sensitivity.py` gains `CompanionKeysTest`: each companion key
   without `sensitivity: security` is one finding naming it; `report_fields: []` is allowed,
   `report_fields: "x"`, `[""]` and `[1]` are findings; `allow_diagnosis: "yes"` and
   `allow_public_repo: 1` are findings; a check with all four keys valid lints clean.
5. The tests above pass, and so do, by name: `tests.test_security_sensitive_oracle`,
   `tests.test_monitor_cli`, `tests.test_lint_monitoring`, `tests.test_label_registry`,
   `tests.test_label_registry_covers_consumers`, `tests.test_monitor_component_label`,
   `tests.test_provision_labels`, `tests.test_monitor_label_drop_line`, `tests.test_monitor_title_cap`.

**Do not touch.** `redaction.py`'s patterns (decision 7); the fingerprint; the agent providers (T02,
T03); docs and examples (T05).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If label provisioning (`labels.py`) would create `security` in a consumer
repository that already uses it with another meaning and a test forbids overwriting a label's
colour or description, block naming the test.
