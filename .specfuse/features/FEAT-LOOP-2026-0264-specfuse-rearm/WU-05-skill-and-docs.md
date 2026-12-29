---
id: FEAT-LOOP-2026-0264/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - plugins/specfuse/skills/unblock-wu/SKILL.md
  - .specfuse/skills/unblock-wu/SKILL.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - docs/skills.md
  - specfuse/loop/data/docs/skills.md
  - tests/test_rearm_skill_docs.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T02:31:03.107525+00:00
duration_seconds: 48.743
cost_usd: 0.262576
input_tokens: 18
output_tokens: 6731
---

# T05 — `/unblock-wu` calls the command; the docs name it

**Objective.** `/unblock-wu`'s `r`, `w` and `u` choices run `python3 -m specfuse.loop.rearm`
instead of describing the frontmatter edit, and the docs say the command exists.

**Context.** `FEAT-LOOP-2026-0264/T05`; `GATE-01.md` clause 5; PLAN.md decisions 5 and 6,
assumption A1 (the skill calls the module form, as `block-feature` calls
`python3 -m specfuse.loop.layout`; `specfuse rearm` follows the umbrella entry). Canonical skill:
`plugins/specfuse/skills/unblock-wu/SKILL.md`; `.specfuse/skills/unblock-wu/SKILL.md` is a
byte-identical copy (`scripts/sync-scaffold.sh`, `tests/test_answer_refs_docs.py`). In §3, replace
the numbered field list, the history-entry YAML and the unsandboxed step 4 with the command line
for each choice (`--reason`, `--reproduced` / `--override`, `--unsandboxed --rationale`,
`--answer-ref`, `--dry-run`), saying what it writes and refuses in one or two sentences; keep the
prompts, the empty-rationale re-prompt, the spinning prompt and its "full reproduction" rule, the
`w` carry step, the unsandboxed security confirmation and LEARNINGS step, §3b (`--done
--evidence`) unchanged, and §4/§5 reduced to "the command reopens the gate and prints the resume
command". Keep every term `tests/test_answer_refs_docs.py` asserts. Docs: the "Re-arm WU frontmatter
additions" section of `docs/methodology.md` and the `/unblock-wu` bullet of `docs/skills.md`; the
packaged copies under `specfuse/loop/data/docs/` must stay identical (`scripts/sync-scaffold.sh`,
`tests/test_scaffold_data_in_sync.py`). Bump the skill's Version section. No CHANGELOG edit (the
close writes the fragment).

**Acceptance criteria.**

1. Red first: `tests/test_rearm_skill_docs.py::SkillCallsCommand::test_skill_runs_rearm` (new) fails
   on HEAD and passes after this unit's edits.
2. `SkillCallsCommand`: both skill copies are identical; each contains
   `python3 -m specfuse.loop.rearm` with `--reason`, `--unsandboxed --rationale`, `--reproduced`
   and `--override`; neither contains the hand-edit instruction "perform ONE frontmatter write".
3. `SkillKeepsRules`: the skill still contains "Per-WU decision required", "The evidence text is the
   operator's, verbatim.", `re-arm rationale required`, and the `--done --evidence` section heading.
4. `DocsNameCommand`: `docs/methodology.md` and `docs/skills.md` contain
   `python3 -m specfuse.loop.rearm`, and each is byte-identical to its packaged copy.

**Do not touch.** Code under `specfuse/loop/` other than the two packaged doc copies; the T01–T04
test modules; other skills.

**Verification.** The narrow tier for `implementation`, plus
`python3 -m unittest tests.test_rearm_skill_docs tests.test_answer_refs_docs tests.test_scaffold_data_in_sync tests.test_operator_escalation_rule tests.test_result_block_audience -b`.

**Escalation triggers.** If a command line the skill needs is missing from `rearm --help`, block
naming the flag: the command is T01–T04's, not this unit's.
