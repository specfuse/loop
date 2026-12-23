---
class: added
trace: FEAT-LOOP-2026-0261
---
Plan lint checks each gate's `oracle_env`: an `ERROR:` when it is present but not a non-empty string, and a `WARN:` when the gate's `feature_oracle` names `localhost`, `127.0.0.1`, `docker` or `curl` and declares no `oracle_env`. (#3768)
