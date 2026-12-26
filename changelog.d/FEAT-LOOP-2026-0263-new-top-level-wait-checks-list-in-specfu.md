---
class: added
trace: FEAT-LOOP-2026-0263
---
New top-level `wait_checks:` list in `.specfuse/verification.yml`: entries with `name`, `command` and optional `timeout_seconds` (default 300). A unit's `waits.check` names an entry; the driver runs that command (never one from the unit) from the repository root, no more often than the unit's `every`. Exit 0 satisfies the wait; another exit or a timeout does not. An unknown name at run time blocks the unit (`blocked_human`) with a message naming it.
