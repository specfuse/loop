---
id: FEAT-LOOP-2026-0254/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - resolve_narrow_selection_config
  - resolve_narrow_selection
  - narrow_fallback_note
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-29T02:44:29.602075+00:00
duration_seconds: 250.478
cost_usd: 0.561796
input_tokens: 22
output_tokens: 13269
---

# T06 — `changed_path_map` is a list of `paths`/`tests` entries a real `verification.yml` can hold

**Objective.** Discharge #3652: turn Definition-of-done clauses 3, 4 and 6 green as amended
(decision 2a in `PLAN.md`), with every map and replay case loaded from a real
`.specfuse/verification.yml` file.

**Context.** `FEAT-LOOP-2026-0254/T06`; `FOLLOW-UPS.md` "Definition of done 3 and 4"; decision
2a. The first close found that `specfuse/loop/_miniyaml.py` accepts only plain-name mapping keys
(`_VALID_KEY_RE`), so a path-keyed map cannot be loaded; the tests passed because
`_RepoCase._verify` hands `verify()` a Python dict. This unit edits `specfuse/loop/loop.py`
(T03's map code), it does not create it. The new shape:

```yaml
changed_path_map:
  - paths: ["src/main/resources/specfuse-generator/csharp/**"]
    tests: ["src/test/java/**/CSharp*Test.java"]
  - paths: ["docs/**", "*.md"]
    tests: []
```

- Each entry is a mapping with exactly the keys `paths` (non-empty list of non-empty
  pathspecs) and `tests` (list of non-empty test paths or pathspecs, possibly empty). A changed
  path matching any of an entry's `paths` selects that entry's `tests`; every rule of clause 3
  is otherwise unchanged (self-selection under `test_roots`, feature folder excluded, `[]`
  means known, unmatched means full command, `inputs:` pathspec semantics, expansion of test
  pathspecs, `always`).
- Anything else under `changed_path_map` is a CONFIGURATION ERROR naming
  `.specfuse/verification.yml`, the gate and the entry (by index), before any gate runs. A
  mapping (the old shape) gets its own message that shows the list shape.
- `selection.changed_path_map` on `gate_result` keeps its meaning (the items the map
  contributed). The fallback note says no `changed_path_map` entry's `paths` match, instead of
  "no key".

**Acceptance criteria.**

1. `_RepoCase._verify` in `tests/test_declared_test_selection.py` writes the gate under test to
   `<repo>/.specfuse/verification.yml` as YAML text and calls `loop.verify()` without `cfg=`,
   so `load_verification()` parses it. Every class of the test module goes through it; no
   test passes `cfg=` to `verify()`. Before the shape change, `TestChangedPathMap` and
   `TestFiringRateReplay` fail with `MiniYAMLError` (record one failing test name and the
   error line in the RESULT's notes); after it, the whole module passes.
2. `TestChangedPathMap` and `TestFiringRateReplay` use the entry shape. The replay's map is
   #3562's, with `paths: ["docs/**"]` and `tests: []` as one entry: all six rows narrow, each
   selection includes the test that caught it, and dropping the C# templates entry makes rows
   1–4 fall back.
3. `TestConfigErrors` covers, from a real file: a mapping in place of the list, an entry
   missing `paths`, an entry with an unknown key, an empty `paths` list, and a non-list
   `tests`. Each is a CONFIGURATION ERROR naming `.specfuse/verification.yml`, the gate and the
   entry index, and no gate runs.
4. `specfuse/loop/_miniyaml.py` is unchanged:
   `git diff --exit-code HEAD -- specfuse/loop/_miniyaml.py` exits 0.
5. `python3 -m unittest tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring tests.test_changed_file_test_selection tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites -b` passes.

**Do not touch.** `specfuse/loop/_miniyaml.py`. `runs_tests:` checks (T07). Docs and the
`verification.yml.example` files (T08). The coverage-derived half.

**Verification.** The narrow tier for `implementation`, plus AC5's command.

**Escalation triggers.** If the parser cannot read the entry shape inside a gate's
`narrow_selection` (nested list of mappings holding flow or block lists), block and quote the
`MiniYAMLError`; do not edit the parser.
