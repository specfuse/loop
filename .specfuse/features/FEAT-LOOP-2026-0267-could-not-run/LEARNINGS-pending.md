<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0267

- [FEAT-LOOP-2026-0267/G1-CLOSE] A mutation probe over a driver-wide `run()` can hang instead of
  failing. Setting the unit status to `pending` after a refused gate made the driver dispatch the
  unit again for ever, so the test suite never returned. Give every probe run a timeout and report a
  timeout as "hung", not as "caught by a failing test".
- [FEAT-LOOP-2026-0267/G1-CLOSE] A config key read in a helper that runs only on an error path is
  validated only when that error happens. `defaults.environment_markers` raised its `ValueError` out
  of `loop.run()` after a dispatched attempt. A new `verification.yml` key needs a check that reads
  it before the first dispatch, or a test that says where the error surfaces.
- [FEAT-LOOP-2026-0267/G1-CLOSE] A function with a config argument that has a default of `None`
  hides a dropped argument. `detect_could_not_run(report, None)` in the broad run passed every test
  because no test declared a project marker on that path. When a call site forwards a config, one
  test should need the config to pass.
