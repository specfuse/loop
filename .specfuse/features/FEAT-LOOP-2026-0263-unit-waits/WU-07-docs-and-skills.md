---
id: FEAT-LOOP-2026-0263/T07
type: implementation
status: pending
attempts: 0
planned_cost_usd: 4.00
effort: medium
produces:
  - tests/test_unit_waits_docs.py
model: sonnet
gate_set: code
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
