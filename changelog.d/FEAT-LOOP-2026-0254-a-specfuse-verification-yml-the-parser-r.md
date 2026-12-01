---
class: changed
trace: FEAT-LOOP-2026-0254
---
A `.specfuse/verification.yml` the parser rejects is now reported by per-attempt verification and `--show-narrow` as a CONFIGURATION ERROR naming the file and line, with the list shape when the rejected line is on or under `changed_path_map`, instead of ending in a `MiniYAMLError` traceback.
