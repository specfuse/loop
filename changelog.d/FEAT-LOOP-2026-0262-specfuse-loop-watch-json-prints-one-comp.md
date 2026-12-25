---
class: added
trace: FEAT-LOOP-2026-0262
---
`specfuse-loop --watch --json` prints one compact JSON line per status change, `{"status": <STATUS.json as read>, "stale": <bool>, "age_seconds": <number>}`, with no line for a heartbeat that moves only `updated_at`, `elapsed_seconds` or the ETA; it exits 0 after the `stopped` line (carrying `stop_reason`), 1 with empty stdout when there is no status file, and writes nothing. `--json` without `--watch` exits 2. The text `--watch` output is unchanged.
