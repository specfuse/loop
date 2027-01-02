---
class: changed
trace: FEAT-LOOP-2026-0271
---
A unit's `task_completed` now carries its cost across every attempt, including attempts a dead driver process flushed before it ended (`cost_usd` and `cumulative_cost_usd` count them; new `last_attempt_cost_usd`, `recovered_cost_usd` and `recovered_attempts`), an `attempt_outcome` whose usage could not be read in full carries `usage_partial` and `usage_partial_reason` (`no_envelope`, `no_total_cost`, `tokens_not_running_total`), and a close prompt gains a `## Recorded cost` section that counts and names those attempts, so `## Cost analysis` no longer reports an unread figure as the spend (#3885).
