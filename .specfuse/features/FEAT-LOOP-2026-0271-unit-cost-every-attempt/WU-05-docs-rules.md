---
id: FEAT-LOOP-2026-0271/T05
type: implementation
status: done
planned_cost_usd: 2.00
model: sonnet
effort: medium
produces:
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - .specfuse/rules/close-discipline.md
  - specfuse/loop/data/rules/close-discipline.md
  - .specfuse/templates/WU.template.md
  - specfuse/loop/data/templates/WU.template.md
  - tests/test_unit_cost_docs.py
runs_tests:
  - tests/test_scaffold_data_in_sync.py
  - tests/test_fold_contract_documented.py
  - tests/test_binding_block_budget.py
gate_set: code
driver_version: 0.38.0
started_at: 2027-01-01T16:55:35.716662+00:00
attempts: 1
duration_seconds: 52.44
cost_usd: 0.376235
input_tokens: 12
output_tokens: 6157
cost_settled_through: 2027-01-01T16:56:28.246675+00:00
---

# T05 — the recovery, the new fields and the partial marker are documented

**Objective.** A reader of the methodology, the close rule and the WU template learns what
`cost_settled_through` is, what `task_completed`'s cost fields now mean, what `usage_partial` and its
three reasons mean, and that a close names partial attempts rather than reconciling against them.

**Context.** `FEAT-LOOP-2026-0271/T05`; `GATE-01.md` clause 5; PLAN.md decisions 1–4, 7, 9. Read the
code T01–T04 shipped first and describe that. If it differs from PLAN.md, say so in the unit's notes.
`docs/methodology.md`: in §2.1's driver-owned list, add `cost_settled_through`. In "Per-attempt outcome
events", add `usage_partial` / `usage_partial_reason` and the three reasons, each with what it leaves
untrusted. In "Re-arm WU frontmatter additions", add the new `task_completed` fields, the recovery of
a dead process's attempts and decision 9's limits. `close-discipline.md`: one paragraph beside the
`## Cost analysis` mention, telling the close to read `## Recorded cost`, to state the partial count,
and to name each partial attempt. `WU.template.md`: a frontmatter note for `cost_settled_through`
beside `folded_through_re_arm`. Rules, templates and docs: edit the canonical file, then copy it to
`specfuse/loop/data/`.

**Acceptance criteria.**

1. Red first: `tests/test_unit_cost_docs.py::UnitCostDocsTest::test_methodology_names_usage_partial_and_settled_marker`
   (new) fails on HEAD.
2. `UnitCostDocsTest`: `docs/methodology.md` names `cost_settled_through`, `usage_partial`, each of
   the three reasons, `last_attempt_cost_usd` and `recovered_cost_usd`. `close-discipline.md` names
   `## Recorded cost` and `usage_partial`. `WU.template.md` names `cost_settled_through`. Each packaged
   copy is byte-identical to its canonical file.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** Code under `specfuse/loop/` (T01–T04); `specfuse/loop/data/schemas/` (decision 7);
the changelog (the close writes it).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a parity or budget test fails on a file not in `produces:`, add it with
`produces_amended:` and say so. If the shipped code contradicts PLAN.md on a field name or reason,
document the code and block with the difference. Do not rename it in the code.

## Notes

Field names and reasons in the shipped code match PLAN.md. Differences in
behaviour, documented as shipped:

- Committed frontmatter figures seed a dispatch only when
  `cost_settled_through` exists (T02's choice; decision 1's amendment does not
  say so).
- Two limits beyond decision 9, from T02's notes: dead attempts behind a
  no-cost block and a re-arm are not recovered; the unplanned-contract-change
  halt emits no `attempt_outcome`.
