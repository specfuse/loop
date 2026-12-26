---
id: FEAT-LOOP-2026-0263/T07
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
effort: medium
produces:
  - tests/test_unit_waits_docs.py
  - docs/methodology.md
  - .specfuse/templates/WU.template.md
  - plugins/specfuse/skills/verification/SKILL.md
  - plugins/specfuse/skills/authoring-work-units/SKILL.md
  - plugins/specfuse/skills/unblock-wu/SKILL.md
  - plugins/specfuse/skills/attention/SKILL.md
  - plugins/specfuse/skills/gate-status/SKILL.md
  - specfuse/loop/data/docs/methodology.md
  - specfuse/loop/data/templates/WU.template.md
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T19:16:51.677704+00:00
duration_seconds: 69.877
cost_usd: 0.264221
input_tokens: 18
output_tokens: 5479
---

# T07 — document `waits:` for unit authors and teach the skills `waiting`

**Objective.** A unit author can write a waiting unit from the docs, and the skills an operator uses
(`unblock-wu`, `attention`, `gate-status`) describe a waiting unit as the driver's to resume, not a
person's.

**Context.** `FEAT-LOOP-2026-0263/T07`; `GATE-01.md` clause 7 (the docs sentence); PLAN.md decisions
1–5. Find where unit front-matter keys are documented for authors (the WU template under
`.specfuse/templates/`, `docs/methodology.md` or `docs/concepts/`, and the `authoring-work-units`
skill) and where `wait_checks:` belongs beside `oracles:` in the verification docs. Skills are
canonical under `plugins/` and synced into `.specfuse/skills/`; templates and docs are canonical under
`.specfuse/`/`docs/` and synced into `specfuse/loop/data/` — read `scripts/sync-scaffold.sh` and the
skills sync for each direction and run them. Add every file you edit to this unit's `produces:`. The
docs show the hub example: a human "release" unit, then a waiting "soak, collect the evidence" unit
with `not_before` or a named check, and return code 4 with `--wait-limit`.

**Acceptance criteria.**

1. Red first: `tests/test_unit_waits_docs.py` (new) fails on HEAD; it asserts that the author docs
   name each `waits:` key with its default, that the verification docs name `wait_checks:`, and that
   the three skills mention `waiting`.
2. Canonical and packaged copies are identical after the sync scripts.
3. `python3 -m unittest tests.test_unit_waits_docs -b` passes, and so do the scaffold and skills
   parity test modules.

**Do not touch.** Code under `specfuse/loop/` other than packaged data copies.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** A template edit that changes what `lint_plan` requires of a new unit: block
and name it.
