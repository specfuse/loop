---
class: added
trace: FEAT-LOOP-2026-0263
---
A work unit can carry a `waits:` block in its front matter (a block mapping): `not_before` (ISO-8601 with an offset), `check` (a name from `wait_checks:`), `every` (minutes, integer >= 1, default 15, only with `check`) and `give_up_after` (a duration, default `7d`, counted from when the unit was first parked). At least one of `not_before` and `check` is required; with both, the check starts at `not_before`. `human`, `close`, `close-intermediate` and `plan-next` units may not carry it. A unit whose dependencies are done and whose wait is unsatisfied is parked instead of dispatched, and dispatched in the same run once the wait is over. Features without `waits:` behave as before.
