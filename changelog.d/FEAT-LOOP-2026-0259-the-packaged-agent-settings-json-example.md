---
class: added
trace: FEAT-LOOP-2026-0259
---
The packaged `agent-settings.json.example` is the default session profile: it allows `Read`, `Glob`, `Grep`, `Edit`, `Write`, `git`, `gh` and `python3 -m unittest`, denies reads of `~/.ssh`, `~/.aws`, `~/.azure` and `~/.config/gcloud`, and allows no network fetch beyond `gh` and `git`. Copy it to `.specfuse/agent-settings.json` to customise; `permissions.allow` replaces the default list. `scripts/sync-scaffold.sh` keeps the canonical and packaged copies identical. (#3642)
