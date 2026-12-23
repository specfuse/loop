---
class: added
trace: FEAT-LOOP-2026-0259
---
A bypass opt-in for agent sessions: `rules.sessions.permission_mode: bypassPermissions` with a non-empty `rules.sessions.bypass_rationale` in `agent-policy.yml`. With both, sessions run `--permission-mode bypassPermissions`, the run summary prints the mode and the rationale, and a `session_profile` event records both. Without the rationale the run stays on `dontAsk` and the summary says the opt-in was ignored. `validate_agent_policy` reports an `ERROR:` for any other `permission_mode` and for a bypass without a rationale; a policy with no `sessions` block validates as before. (#3642)
