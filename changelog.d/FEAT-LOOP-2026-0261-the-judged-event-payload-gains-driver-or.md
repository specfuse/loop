---
class: added
trace: FEAT-LOOP-2026-0261
---
The `judged` event payload gains `driver_oracle` (`trusted: true`, or `trusted: false` with `reason` set to the first failing condition: `no_oracle_run`, `no_oracle_env`, `env_reachable`, `oracle_failed` or `tree_changed`) and `settled_by_driver_record` (the criteria the judge listed; an empty list when none). A judge that did not run (`judge_disabled`, no resolvable gate start) emits neither field. (#3768)
