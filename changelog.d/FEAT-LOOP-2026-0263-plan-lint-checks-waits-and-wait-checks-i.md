---
class: added
trace: FEAT-LOOP-2026-0263
---
Plan lint checks `waits:` and `wait_checks:`: it reports, naming the key, a `waits:` with neither `not_before` nor `check`, a `not_before` with no offset or not ISO-8601, a `check` not in `wait_checks:`, an `every` that is not an integer >= 1 or is set without `check`, an invalid `give_up_after`, an unknown `waits:` key, and `waits:` on a `human`, `close`, `close-intermediate` or `plan-next` unit; a `wait_checks:` entry without `name` or `command`, or with a duplicate name, is reported too. The unit authoring docs and the `unblock-wu`, `attention` and `gate-status` skills describe `waiting`.
