---
class: added
trace: FEAT-LOOP-2026-0259
---
The agent run summary lists the calls the session profile denied: a `denied tool calls:` section with each call as `Bash(<first word>)` or `Tool(<path>)` and a count across the run, then a pointer to `.specfuse/agent-settings.json` for tuning. A run with no denials prints no such section. Both envelope parsers now carry `permission_denials` as labels in a session's usage. (#3642)
