---
class: added
trace: FEAT-LOOP-2026-0260
---
New optional `components[].issue_cap` key in `monitoring.yml`: a positive integer, the most new issues one run creates for that component (default 10). The monitoring linter (`lint_monitoring.py`, also run by `specfuse monitor run`) rejects zero, negative, boolean and non-integer values naming the component; `specfuse monitor run --dry-run` reports per component how many findings would be created and how many rolled up. The key is documented in `monitoring.yml.example` and `docs/concepts/monitoring-schema.md`. (#3593)
