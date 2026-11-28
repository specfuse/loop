---
id: FEAT-LOOP-2026-0254/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - resolve_narrow_test_selection
  - resolve_narrow_selection_config
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-28T23:23:55.597490+00:00
duration_seconds: 259.912
cost_usd: 0.638604
input_tokens: 22
output_tokens: 22232
---

# T03 — a per-gate `changed_path_map` and `always` add the tests changed paths break

**Objective.** Turn Definition-of-done clauses 3 and 4, and the map half of clause 6, green.

**Context.** `FEAT-LOOP-2026-0254/T03`; decisions 2, 3 and 4 in `PLAN.md`; #3562's table for
the replay.

- In `specfuse/loop/loop.py`, `resolve_narrow_selection_config` reads two more optional keys, `changed_path_map` and
  `always`, validating their types (clause 6) and leaving the absent-key result unchanged.
- The attempt's changed paths: `git diff --name-only HEAD` plus `git ls-files --others
  --exclude-standard`, minus every path under the feature folder `verify()` was given.
  Computed only when some narrow-tier gate declares `narrow_command`, as
  `attempt_changed_source_lines` is today.
- Selection per changed path: under `test_roots` selects itself; otherwise every map key it
  matches contributes its entries; matched only by `[]` entries adds nothing; matching no key
  forces the full command. Match keys with the same pathspec semantics as
  `gate_cache_key`'s `git ls-files -- <spec>` (decision 3); expand pathspec entries to the
  test files they match. `always` joins any selection that narrows. The result joins T01's
  union and goes through the same rendering.
- The coverage-derived half is untouched (decision 4): the declared map is consulted whenever a
  gate declares it, whatever `CHANGED_FILE_SELECTION_ENABLED` says.

**Acceptance criteria.**

1. `tests.test_declared_test_selection.TestChangedPathMap` fails on HEAD and passes after
   (remove its skip). From the stub runner's arguments: a mapped source change selects its
   tests; a changed test file selects itself; a `[]`-mapped change adds nothing and narrows;
   an unmapped change runs the full command; a change only inside the feature folder adds
   nothing and narrows; `always` joins a narrowing selection and does not stop a fallback; a
   pathspec entry expands to the matching test files. Each narrowing case is paired with the
   one-path change that makes it fall back.
2. `TestFiringRateReplay` passes: the five rows of #3562's table plus a docs-only change, under
   a Maven-shaped tree with #3562's map and `"docs/**": []`, all narrow and each of the five
   selects the test named in that row; with one map key removed, its row falls back.
3. `TestConfigErrors`'s map cases pass: a non-mapping `changed_path_map`, a non-list value, a
   non-list `always`, and a pathspec entry matching no file are each a CONFIGURATION ERROR
   naming the gate and the entry, with no runner call.
4. Show `TestFiringRateReplay` fails with the "under `test_roots` selects itself" rule removed,
   and with the feature-folder exclusion removed (state both in the RESULT's notes).
5. `python3 -m unittest tests.test_language_aware_narrow_selection tests.test_changed_file_test_selection tests.test_gate_parallel_cache -b` passes.

**Do not touch.** `runs_tests:` (T01, T02). `gate_result` and the note wording (T04). Docs
(T05). `select_tests_for_changed_files`, `CHANGED_FILE_SELECTION_ENABLED`, the coverage map.

**Verification.** The narrow tier for `implementation`, plus AC5's command.

**Escalation triggers.** If `git ls-files` pathspec semantics cannot express one of #3562's
rows, block and name the row rather than adding a second glob dialect.
