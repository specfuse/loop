---
class: added
trace: FEAT-LOOP-2026-0254
---
Each per-attempt `gate_result` event of a gate declaring `narrow_command` carries a `selection` object: `narrowed`, the items from `produces`, `runs_tests`, `changed_path_map` and `always`, and the `unmapped` paths.
