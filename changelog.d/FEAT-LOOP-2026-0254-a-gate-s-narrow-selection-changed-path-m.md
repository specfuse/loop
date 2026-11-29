---
class: added
trace: FEAT-LOOP-2026-0254
---
A gate's `narrow_selection.changed_path_map`, a list of `{paths: [...], tests: [...]}` entries, maps changed paths to the tests they call for; a changed path that matches no entry and does not select itself makes the gate run its full command. Known limit: a map written instead as a mapping keyed by a path or glob is reported as a YAML parse error for verification.yml, not as a CONFIGURATION ERROR that shows the list shape.
