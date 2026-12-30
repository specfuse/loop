---
id: FEAT-LOOP-2026-0265/T05
type: implementation
status: done
planned_cost_usd: 2.00
model: sonnet
effort: medium
produces:
  - .specfuse/rules/planning-discipline.md
  - specfuse/loop/data/rules/planning-discipline.md
  - .specfuse/templates/GATE.template.md
  - specfuse/loop/data/templates/GATE.template.md
  - plugins/specfuse/skills/arm-gate/SKILL.md
  - .specfuse/skills/arm-gate/SKILL.md
  - plugins/specfuse/skills/draft-feature/SKILL.md
  - .specfuse/skills/draft-feature/SKILL.md
  - plugins/specfuse/skills/authoring-work-units/SKILL.md
  - .specfuse/skills/authoring-work-units/SKILL.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_oracle_reach_docs.py
runs_tests:
  - tests/test_scaffold_data_in_sync.py
  - tests/test_skills_vendored_in_sync.py
  - tests/test_gate_oracle_env_lint.py
  - tests/test_planning_cost_floor.py
  - tests/test_lint_planning_sections.py
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-30T01:20:19.886065+00:00
attempts: 1
duration_seconds: 45.777
cost_usd: 0.239888
input_tokens: 20
output_tokens: 5827
---

# T05 — the arm, draft and authoring surfaces say the oracle must pass after every unit

**Objective.** An author drafting a gate, and an operator arming one, learn from the rules, the GATE
template and the three skills that the driver runs the oracle after every unit, that
`specfuse lint` reports a needed file a later unit produces, that `--arming` refuses on it, and that
the fix is a skipped skeleton created by the first unit.

**Context.** `FEAT-LOOP-2026-0265/T05`; `GATE-01.md` clause 5; PLAN.md decisions 7, 8, 10–12, 23,
25. Read the code T01–T04 shipped first and describe it; if it differs from PLAN.md, say so in the
unit's notes. `planning-discipline.md`: a §6 "The oracle passes after every unit" in the file's
shape (rule, the check and `--arming`, provenance: FEAT-LOOP-2026-0262 gate 2 and #3839), and its
closing "Why these live together" paragraph names §6. `.specfuse/templates/GATE.template.md`,
`Arming discipline`: one bullet, run `specfuse lint --arming` and fix each oracle-reach ERROR before flipping drafts.
`/arm-gate` step 3: run `specfuse lint --arming <feature-dir>`; a definite oracle-reach finding is
revise-or-reject input, not a note. `/draft-feature` step 5's walking-skeleton bullet: the first
unit creates every module the oracle names, cases skipped naming their owner; step 6: the lint's
oracle-reach line is fixed before reporting. `/authoring-work-units` §14: one paragraph, the same
rule. `docs/methodology.md` §2.1 `feature_oracle`: one sentence. Rules and templates: edit
`.specfuse/`, copy to `specfuse/loop/data/`. Skills: edit `plugins/specfuse/skills/<name>/SKILL.md`,
copy to `.specfuse/skills/<name>/SKILL.md`. Methodology: edit `docs/`, copy to
`specfuse/loop/data/docs/`.

**Acceptance criteria.**

1. Red first: `tests/test_oracle_reach_docs.py::OracleReachDocsTest::test_each_surface_names_the_check_and_the_fix`
   (new) fails on HEAD.
2. `OracleReachDocsTest`: `planning-discipline.md` has a `## 6.` heading naming the oracle and
   "every unit", and names `--arming` and "skipped"; the GATE template and `/arm-gate` name
   `specfuse lint --arming`; `/draft-feature` and `/authoring-work-units` name "skipped" and the
   first unit; `docs/methodology.md` names "after every unit"; every packaged and vendored copy in
   `produces:` is byte-identical to its canonical file.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** Code under `specfuse/loop/` other than the packaged copies in `produces:`
(T01–T04); `.specfuse/LEARNINGS.md` (its entry stays as provenance); other rules and skills.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** A parity test failing on a file not in `produces:`: add it via
`produces_amended:` and say so. If the shipped behaviour contradicts PLAN.md in a way the docs would
have to state, block with the difference rather than documenting either side.
