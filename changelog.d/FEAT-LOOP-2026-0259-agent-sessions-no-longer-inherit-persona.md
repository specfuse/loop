---
class: changed
trace: FEAT-LOOP-2026-0259
---
Agent sessions no longer inherit personal permission settings. Every headless `claude` session a `specfuse-agent` run starts now runs with `--permission-mode dontAsk --setting-sources project` and a project-controlled `--settings` profile, so a personal `bypassPermissions` default in `~/.claude` never reaches an unattended session: a call the profile does not allow is denied, never prompted, and the session carries on. The profile is `.specfuse/agent-settings.json` when present, else the packaged default, plus one `Bash(<command>:*)` allow rule per `verification.yml` gate command; a profile that is not valid JSON, or whose `permissions.allow` is not a list of strings, stops the run before any item. Attended CLIs and a hand-run driver are unchanged. (#3642)
