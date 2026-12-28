---
id: FEAT-LOOP-2026-0269/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
effort: medium
produces:
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
  - docs/concepts/monitoring-to-fix.md
  - specfuse/loop/data/docs/concepts/monitoring-to-fix.md
  - docs/concepts/monitoring-runners.md
  - specfuse/loop/data/docs/concepts/monitoring-runners.md
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
  - tests/test_security_sensitive_docs.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T21:48:35.851704+00:00
duration_seconds: 104.772
cost_usd: 0.325292
input_tokens: 22
output_tokens: 7325
---

# T05 — document the keys and the guarantees

**Objective.** A person configuring monitoring learns from the schema doc, the finding-to-fix doc,
the runners doc and the example how to mark a check security-sensitive, what the issue then holds,
and what automation will and will not do with it.

**Context.** `FEAT-LOOP-2026-0269/T05`; `GATE-01.md` clause 8; PLAN.md decisions 1–6, 8, 9, 12–15
and the known limit. Canonical sources: `docs/concepts/*.md` are copied to
`specfuse/loop/data/docs/concepts/` by `scripts/sync-scaffold.sh` (listed in
`scripts/sync-scaffold-docs.txt`); `.specfuse/monitoring.yml.example` is copied to
`specfuse/loop/data/monitoring.yml.example`. Edit the canonical files, run the script, and check
`tests/test_scaffold_data_in_sync.py`. What to write: in `monitoring-schema.md`, a section after
"Check types" on the keys every check type accepts (`sensitivity`, `report_fields`,
`allow_diagnosis`, `allow_public_repo`: values, defaults, the lint rules, that they are additive);
in `monitoring-to-fix.md`, under stages 2–5 and "Review and merge", what a sensitive finding's
issue holds (and that failure class, signature and instances are left out), the `security` label,
the public-repository refusal and its fail-closed read, no automatic diagnosis unless allowed, the
`rediagnose` refusal comment, autofix declined with `security_sensitive`, the bug lane skipping
`monitoring-finding` + `security`, and the edit-history limit; in `monitoring-runners.md`
"What a finding contains", the sensitive variant and the dry-run listing. The example declares one
commented sensitive `invariant` check with `report_fields`. Read the shipped code from T01–T04
first: describe what it does, not what this unit's Context says, and say so if they differ.

**Acceptance criteria.**

1. Red first: `tests/test_security_sensitive_docs.py::SecuritySensitiveDocsTest::test_schema_doc_names_every_key`
   (new) fails on HEAD.
2. `SecuritySensitiveDocsTest` asserts: the schema doc names the four keys and `security`; the
   finding-to-fix doc names the `security` label, `allow_public_repo`, `allow_diagnosis`,
   `security_sensitive` and the edit-history limit; the runners doc's "What a finding contains"
   section names the sensitive variant; the example parses, lints clean, and contains a
   `sensitivity: security` check. The packaged copies are byte-identical to their canonical files
   after `scripts/sync-scaffold.sh`.
3. The test in criterion 1 passes, and so do, by name: `tests.test_scaffold_data_in_sync`,
   `tests.test_lint_monitoring`, `tests.test_lint_monitoring_sensitivity`, and every test module
   that reads the monitoring docs or example (`grep -ln "monitoring-schema\|monitoring-to-fix\|monitoring.yml.example" tests/*.py`).

**Do not touch.** Code under `specfuse/` other than the packaged docs and example; rules under
`.specfuse/rules/`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** A docs-parity or link test that needs a file this unit does not list in
`produces`: add it and say so. A behaviour in the code that contradicts PLAN.md: document the code,
and report the difference in the unit's notes.
