---
id: FEAT-LOOP-2026-0266/T06
type: implementation
status: done
planned_cost_usd: 3.00
effort: medium
produces:
  - .specfuse/verification.yml.example
  - specfuse/loop/data/verification.yml.example
  - .specfuse/rules/verification-discipline.md
  - specfuse/loop/data/rules/verification-discipline.md
  - .specfuse/rules/result-contract.md
  - specfuse/loop/data/rules/result-contract.md
  - .specfuse/rules/close-discipline.md
  - specfuse/loop/data/rules/close-discipline.md
  - .specfuse/templates/WU.template.md
  - specfuse/loop/data/templates/WU.template.md
  - plugins/specfuse/skills/verification/SKILL.md
  - .specfuse/skills/verification/SKILL.md
  - plugins/specfuse/skills/derive-verification/SKILL.md
  - .specfuse/skills/derive-verification/SKILL.md
  - tests/test_close_suite_docs.py
runs_tests:
  - tests/test_scaffold_data_in_sync.py
  - tests/test_skills_vendored_in_sync.py
  - tests/test_binding_block_budget.py
  - tests/test_dispatch_preamble_rules_pointer.py
  - tests/test_declared_test_selection.py
  - tests/test_close_profile_docs.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:41:13.619451+00:00
attempts: 1
duration_seconds: 117.242
cost_usd: 0.315642
input_tokens: 32
output_tokens: 7688
---

# T06 — `tier: close` is documented wherever `tier: broad` is

**Objective.** An author learns from the verification.yml example, the rules, the WU template and
the two verification skills what `tier: close` does, when to use it, and that a session never runs
it; a close learns from `close-discipline.md` that a driver record at the current key may be cited.

**Context.** `FEAT-LOOP-2026-0266/T06`; `GATE-01.md` clause 7; PLAN.md decisions 1, 2, 5, 9, 14,
16, 21, 23. Read the code T01–T05 shipped first and describe it; if it differs from PLAN.md, say so
in the unit's notes. `verification.yml.example`: a `tier: close` paragraph beside the `tier: broad`
one (once per tree before the terminal close, green-only reuse, the key ignores `.specfuse/` and the
changelog, a red run halts, `needs:` only within the close set, an example gate). `derive-verification`:
a long end-to-end suite a close would otherwise run in-session becomes a `tier: close` gate.
`verification` skill, `result-contract.md`, `WU.template.md`, `verification-discipline.md`: name
`tier: close` wherever `tier: broad` is excluded from the session's tier. The binding block is at
2479 of 2500 words (`loop.binding_block_word_count()`), and `result-contract.md` is in it: keep that
edit within the headroom, trimming the same file if needed. `close-discipline.md` §5: decision 23.
Rules and templates: edit `.specfuse/`, copy to `specfuse/loop/data/`. Skills: edit
`plugins/specfuse/skills/verification/SKILL.md` and `plugins/specfuse/skills/derive-verification/SKILL.md`,
copy each to `.specfuse/skills/verification/` and `.specfuse/skills/derive-verification/`.

**Acceptance criteria.**

1. Red first: `tests/test_close_suite_docs.py::CloseSuiteDocsTest::test_every_tier_broad_surface_names_tier_close`
   (new) fails on HEAD.
2. `CloseSuiteDocsTest`: each canonical file in `produces:` other than the test names
   `tier: close`; `verification.yml.example` names `close_suite`, `_reuse_tree_key`'s exclusions
   and the halt reason; `close-discipline.md` §5 names the driver record and "current key"; every
   packaged and vendored copy is byte-identical to its canonical file.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** Code under `specfuse/loop/` (T01–T05); this repository's own
`.specfuse/verification.yml` (no `tier: close` gate is declared here; PLAN.md decision 27);
`docs/methodology.md`.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** A parity or budget test failing on a file not in `produces:`: add it via
`produces_amended:` and say so. If the binding block cannot stay under its cap without cutting a
rule's meaning, block with the word counts.
