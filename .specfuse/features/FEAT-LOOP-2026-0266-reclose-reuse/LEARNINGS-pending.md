<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0266

- [FEAT-LOOP-2026-0266/G1-CLOSE] A fixture test must keep every file it writes inside a directory it
  cleans up. `test_probe_baseline_does_not_run_a_close_gate` wrote its counter beside the fixture, in the
  shared temporary directory; once a mutant ran the gate, the file stayed and the test failed on every
  later run, so the first pass of 17 mutation probes reported all of them "caught" for a reason that had
  nothing to do with them. When a probe pass reports everything caught, look at which test failed and
  whether it fails on the unmodified tree run twice in a row.
- [FEAT-LOOP-2026-0266/G1-CLOSE] A test that builds an object and renders it does not assert the call
  that builds it. The judge's section and the close prompt's section were tested through their formatter
  and bundle; the one line in `loop.py` that hands the records to the judge was tested by nothing, and
  passing `None` there stayed green. For each value a feature threads through a call, one test goes
  through the real caller with the consumer stubbed and reads what it received.
- [FEAT-LOOP-2026-0266/G1-CLOSE] A saving a feature claims for a consumer can show up in the feature's
  own log by accident, and should be read there before it is predicted. This close's own broad run was a
  `broad_run_reused` (a 1913.1-second run not repeated across an operator halt that touched only
  `.specfuse/`), the first reuse the plan could point to; the close suite's saving still has no
  observation, so it is stated as a prediction with the events that would falsify it.
