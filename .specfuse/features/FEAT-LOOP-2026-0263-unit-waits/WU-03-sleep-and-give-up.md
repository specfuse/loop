---
id: FEAT-LOOP-2026-0263/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/loop.py
  - tests/test_unit_waits.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T18:59:37.213829+00:00
duration_seconds: 295.483
cost_usd: 0.659813
input_tokens: 42
output_tokens: 19209
---

# T03 — sleep within `--wait-limit`, exit beyond it, give up after `give_up_after`

**Objective.** A run left with only waiting units sleeps until the next tick when it is close, exits
4 when it is far, and a wait that outlives `give_up_after` becomes a person's problem.

**Context.** `FEAT-LOOP-2026-0263/T03`; `GATE-01.md` clauses 3 and 4; PLAN.md decisions 1, 3 and 5.
Add `--wait-limit` to the driver's argument parser (`loop.py`, `ap.add_argument` block; a duration,
default `60m`, `0` disables sleeping; `parse_duration_seconds` exists in the package) and thread it to
`run()`. The next tick is the earliest of every waiting unit's `not_before` (if in the future) and
`wait_checked_at + every`. Sleep through an injectable sleeper; after waking, re-evaluate every
waiting unit, then continue the run loop. Polling precedent: `bug_lane_run.pr_ci_conclusion`
(injectable clock and sleep). Giving up reuses the human-unit halt: `halt_for_human_unit` /
`format_human_unit_brief` for the shape of the brief, with what was awaited and the last check's exit
and time.

**Acceptance criteria.**

1. Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `SleepWithinLimitTest`,
   `ExitBeyondLimitTest`, `GiveUpTest`.
2. `SleepWithinLimitTest`: a tick 20 minutes ahead with the default limit makes the run call the
   sleeper once with about 20 minutes, then dispatch the unit whose wait is now satisfied, and return
   as the run otherwise would; a check still failing after the sleep leads to the next tick or exit.
3. `ExitBeyondLimitTest`: a tick 3 hours ahead, or any tick with `--wait-limit 0`, returns 4 without
   sleeping; a run that still has a runnable unit dispatches it before considering the wait.
4. `GiveUpTest`: `waiting_since` older than `give_up_after` (default `7d`; a configured `2h` honoured)
   sets the unit `blocked_human` and the run returns 1 with a brief naming the wait and the last check
   result.
5. `python3 -m unittest tests.test_unit_waits -b` passes, and so does `tests.test_human_work_unit`.

**Do not touch.** STATUS.json and events (T05).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If the run loop's structure makes a re-evaluation after sleeping re-enter
gate selection, keep it inside the same gate and say so.
