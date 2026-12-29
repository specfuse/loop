---
id: FEAT-LOOP-2026-0272/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
effort: medium
produces:
  - .specfuse/rules/close-discipline.md
  - specfuse/loop/data/rules/close-discipline.md
  - plugins/specfuse/skills/draft-feature/SKILL.md
  - .specfuse/skills/draft-feature/SKILL.md
  - plugins/specfuse/skills/arm-gate/SKILL.md
  - .specfuse/skills/arm-gate/SKILL.md
  - specfuse/loop/adopt_feature.py
  - tests/test_close_profile_docs.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:42:08.884227+00:00
duration_seconds: 105.91
cost_usd: 0.415729
input_tokens: 30
output_tokens: 8766
---

# T06 — the rule, the two skills and the adopted close scaffold say what the code now does

**Objective.** An author learns from `close-discipline.md`, `/draft-feature` and `/arm-gate` which
profile a close runs under, what each requires, and when `full` comes back; an adopted feature's
scaffolded close asks only for what `light` requires.

**Context.** `FEAT-LOOP-2026-0272/T06`; `GATE-01.md` clause 7; PLAN.md decisions 9, 11–15, 18–21.
Read the shipped code from T01–T05 first: describe what it does, and if it differs from PLAN.md, say
so in the unit's notes. Rule: a new section in `.specfuse/rules/close-discipline.md` (after §1a) on
the two profiles, the default, the key, what `light` leaves optional, the minimum
`RETROSPECTIVE.md`, the planned-versus-shipped check and its halt, the off-plan fallback, and why
(#3936's evidence); §3 gains a pointer to it. State when each mechanism fires, not a best case
(`[FEAT-LOOP-2026-0054/G1-CLOSE]`); the registry stays the one list. Copy to
`specfuse/loop/data/rules/close-discipline.md`. Skills: edit the canonical
`plugins/specfuse/skills/{draft-feature,arm-gate}/SKILL.md` and copy each byte for byte to
`.specfuse/skills/`. `/draft-feature` step 4: recommend `light` for a standalone feature with one
gate and at most 5 substantive units, write `close_profile: light`, and never write it for an
adopted feature (its default). `/arm-gate`: run `python3 -m specfuse.loop.close_profile <dir> --gate <N>`
for the gate being armed and show the line. Scaffold: `adopt_feature._close_wu(feature_id, ...)`
takes whether the candidate has an initiative; when it does, criterion 1 asks for `## Measurements`
and the tagged `## Consumer-visible contract changes` instead of per-clause records and a
`## Cost analysis`.

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_docs.py::CloseProfileDocsTest::test_rule_names_both_profiles_and_the_fallback`
   (new) fails on HEAD.
2. `CloseProfileDocsTest` asserts: the rule names `close_profile`, `full`, `light`, `initiative:`,
   the off-plan signal, `contract_changes_acknowledged` and close-p, and its packaged copy is
   byte-identical; `/draft-feature` names `close_profile: light` and the threshold; `/arm-gate`
   names the CLI; both skills' vendored copies are byte-identical. `AdoptedCloseScaffoldTest`: the
   close `adopt_feature` writes for a candidate with an initiative names `## Measurements` and
   `planned:` and not `## Cost analysis`; without one, it equals HEAD's body.
3. The test in criterion 1 passes, and so do, by name: `tests.test_scaffold_data_in_sync`,
   `tests.test_skills_vendored_in_sync`, `tests.test_draft_feature_answers_mode`,
   `tests.test_adopt_feature`, `tests.test_adopt_scaffold_contract`,
   `tests.test_load_bearing_close_lint`, and every module that reads the rule
   (`grep -ln "close-discipline" tests/*.py`).

**Do not touch.** Code under `specfuse/loop/` other than `adopt_feature.py` and the packaged rule;
`docs/methodology.md` (its §6 is untouched by this feature); other rules under `.specfuse/rules/`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** A parity or link test needing a file not in `produces`: add it and say so.
A test pinning the adopted close body for a candidate without an initiative fails: the
standalone path changed, fix the change.
