<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0263

- [FEAT-LOOP-2026-0263/G1-CLOSE] A test that injects a fake sleeper and a fake clock has to bound the
  fake. When the fake sleeper does not advance the clock, a wrong sleep argument turns the run loop
  into an infinite loop and the suite hangs instead of failing; the probe that exposed it ran for
  nine minutes. Make the fake raise after a fixed number of calls and assert what it was called
  with.
- [FEAT-LOOP-2026-0263/G1-CLOSE] A flag tested only through the function it feeds (`run(wait_limit_seconds=...)`)
  leaves the command-line wiring free to rot: dropping the argument in `main()` and changing the
  argparse default both survived every test. When a unit adds a flag, one criterion should drive
  `main()` or the parser.
- [FEAT-LOOP-2026-0263/G1-CLOSE] Tests that bracket a documented default with two values (6 and 8
  days for a `7d` default) pin nothing between them. Put one age on each side of the default,
  as close as the units allow.
- [FEAT-LOOP-2026-0263/G1-CLOSE] A mutation probe that edits one occurrence of a string a test
  looks for anywhere in a file is not a probe (the verification skill's heading survived because
  the body still held the string). Check the count of the string first, and replace every
  occurrence.
