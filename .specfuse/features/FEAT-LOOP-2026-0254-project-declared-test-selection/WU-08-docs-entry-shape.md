---
id: FEAT-LOOP-2026-0254/T08
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.25
produces:
  - .specfuse/verification.yml.example
  - specfuse/loop/data/verification.yml.example
  - plugins/specfuse/skills/verification/SKILL.md
  - .specfuse/skills/verification/SKILL.md
  - tests/test_declared_test_selection.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-29T02:55:20.398154+00:00
duration_seconds: 115.879
cost_usd: 0.289861
input_tokens: 20
output_tokens: 5860
---

# T08 — the shipped example uses the entry shape, and a test loads it

**Objective.** Turn Definition-of-done clause 8 green again after decision 2a, with the
shipped example proven loadable.

**Context.** `FEAT-LOOP-2026-0254/T08`; decision 2a in `PLAN.md`. T05 documented the old
key-per-path shape; once uncommented, `.specfuse/verification.yml.example`'s
`changed_path_map` block fails to load with `MiniYAMLError`. Canonical sources:
`.specfuse/verification.yml.example` (mirrored to `specfuse/loop/data/` by
`scripts/sync-scaffold.sh`) and `plugins/specfuse/skills/verification/SKILL.md` (mirrored to
`.specfuse/skills/` by the same script).

**Acceptance criteria.**

1. The example's `changed_path_map` documentation and its Maven example use the entry shape
   (`- paths: [...]` / `tests: [...]`), with #3562's entries and a `paths: ["docs/**"]`,
   `tests: []` entry. `grep -rn "changed_path_map" docs plugins .specfuse/*.example .specfuse/rules .specfuse/templates`
   is run and recorded in the RESULT's notes; every hit describing the map's shape describes
   the entry shape.
2. A new test, `TestShippedExampleLoads` in `tests/test_declared_test_selection.py`, reads
   `.specfuse/verification.yml.example`, uncomments the example gate block containing
   `changed_path_map`, writes it as a temporary `.specfuse/verification.yml`, and asserts
   `loop.load_verification()` returns that gate with a list of entries under
   `narrow_selection.changed_path_map`. It fails before AC1's edit (record that in the
   RESULT's notes) and passes after.
3. `scripts/sync-scaffold.sh` reports the mirrors synced, and
   `python3 -m unittest tests.test_scaffold_data_in_sync tests.test_declared_test_selection -b` passes.

**Do not touch.** Selection code (T06, T07). This repository's own `.specfuse/verification.yml`.
`docs/methodology.md` (it names the keys, not the map's shape; change it only if AC1's grep
shows it describes the shape).

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If the example's commented block cannot be uncommented mechanically
(mixed explanatory and example comments in one block), restructure it so it can and say so in
the RESULT; do not make the test parse prose.
