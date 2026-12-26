<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0263

Proof gaps found by the close's mutation probes. In each, the unmodified code behaves as the clause
says; the tests do not pin it. Per `GATE-01.md` they are follow-ups and do not make the verdict
`not_met`. Probe ids are from the close's scratch run (see `RETROSPECTIVE.md` "Mutation probe").

### 1. `waiting_since` is written once, across a re-park

**Tracked as #3872.**

- **Criterion (PLAN.md decision 5):** "A unit whose dependencies are done and whose wait is
  unsatisfied is set `waiting` (with `waiting_since`, written once, for `give_up_after`)."
- **Evidence:** probe `c1-since-overwrite` (`if not wu.waiting_since:` made `if True:` in
  `apply_waits`): all five unit-waits modules green. `ResumeOnTimeTest` asserts it stays as written
  on resume only; no test parks a unit that already carries a `waiting_since`.
- **Re-run condition:** a test that parks a unit whose front matter already has `waiting_since` and
  asserts the value is unchanged; the probe then fails.

### 2. The default `give_up_after` is `7d`

**Tracked as #3873.**

- **Criterion (clause 4):** "Past `give_up_after` (default `7d`) since `waiting_since`..."
- **Evidence:** probe `c4-default` (`WAIT_GIVE_UP_DEFAULT = "7d"` changed to `"6d"`): green.
  `GiveUpTest` uses ages of 6 and 8 days, so any default between them passes.
- **Re-run condition:** a test with ages just under and just over 7 days (for example 6d23h and
  7d1h); the probe then fails.

### 3. `--wait-limit` reaches `run()` from the command line

**Tracked as #3874.**

- **Criterion (clause 3):** "a next tick within `--wait-limit` (default `60m`) makes the run sleep
  ... `--wait-limit 0`, makes the run exit with return code 4."
- **Evidence:** probes `c3-cli-unwired` (`main()` no longer passes `wait_limit_seconds` to `run()`)
  and `c3-cli-default` (the argparse default changed to `"0"`): both green. The tests call
  `loop.run(wait_limit_seconds=...)` and `parse_wait_limit` directly; none goes through `main()`.
- **Re-run condition:** a test that runs `main()` (or the argument parser) with no flag, with
  `--wait-limit 0` and with a bad value, and asserts the limit `run()` receives and the error.

### 4. `wait_check_ran` carries the check's duration

**Tracked as #3875.**

- **Criterion (WU-05 criterion 3):** "`wait_check_ran` (exit code, duration, output tail) ... emitted
  at the matching moments."
- **Evidence:** probe `c6-duration-field` (`duration_seconds` forced to `0`): green. The exit code
  and output tail are pinned (probes `c6-exit-code-field`, `c6-tail-field` caught).
- **Re-run condition:** a test with a fake monotonic clock that asserts the event's
  `duration_seconds` equals the elapsed time.

### 5. The progress hook says no person is needed for a parked unit

**Tracked as #3876.**

- **Criterion (clause 6):** "`unit_waiting` ... forwarded by the progress hook."
- **Evidence:** probe `c6-hook-message` (the message changed to "blocked: person needed"): green;
  `ProgressHookTest` asserts the event is forwarded, not what it says.
- **Re-run condition:** assert the forwarded message for `unit_waiting` does not read as a block.

### 6. A quoted `every: "0"` is reported by lint

**Tracked as #3877.**

- **Criterion (clause 7):** "an `every` that is not an integer >= 1".
- **Evidence:** probe `c7-every-str` (the digit-string branch made `ok = True`): green. The integer
  cases are covered.
- **Re-run condition:** a `WaitsRulesTest` case with `every: "0"` (quoted) that expects a finding
  naming `waits.every`.

### 7. The sleeper's argument is asserted

**Tracked as #3878.**

- **Criterion (clause 3):** "makes the run call the sleeper once with about 20 minutes" (WU-03
  criterion 2).
- **Evidence:** probe `c3-sleep-zero` (`_wait_sleep(max(_delay, 0))` made `_wait_sleep(0)`): the
  run never reaches the tick and loops without end, so the probe was killed after about 9 minutes;
  no assertion failed. A test run would hang instead of failing.
- **Re-run condition:** make the fake sleeper in `SleepWithinLimitTest` record its argument and
  raise after a bounded number of calls, and assert the recorded argument is about 20 minutes.
