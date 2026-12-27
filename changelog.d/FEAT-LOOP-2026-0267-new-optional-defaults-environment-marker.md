---
class: added
trace: FEAT-LOOP-2026-0267
---
New optional `defaults.environment_markers` key in `.specfuse/verification.yml`: a list of `{pattern, class}` entries (`pattern` a regular expression, `class` `sandbox` or `environment`) that the gate-failure classifier applies before the built-in catalogue. An entry with no `pattern`, a pattern that does not compile, or any other `class` raises a `ValueError` naming the entry; a `verification.yml` without the key behaves as before. (#3870)
