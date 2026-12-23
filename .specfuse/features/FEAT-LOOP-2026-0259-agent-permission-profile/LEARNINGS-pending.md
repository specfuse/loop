<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0259

- [FEAT-LOOP-2026-0259/G1-CLOSE] A clause that names an artifact ("reach its attempt's usage in
  `events.jsonl`") needs a test that reads that artifact, or an event built by the code that
  writes it. T06's test stopped at the value `dispatch()` returns; the field never reached the
  event and every test stayed green. A WU criterion that restates the clause shorter ("yields an
  attempt usage containing …") loses the artifact and the test follows the shorter wording.
- [FEAT-LOOP-2026-0259/G1-CLOSE] Tests that dispatch through `loop.dispatch` create
  `~/.claude/session-env`; under a sandbox that denies the path they error with
  `cannot create a directory under …/session-env`, and ten `test_judge_close_path` tests fail with
  nothing wrong in the tree. Run those modules unsandboxed before reading the failure as a defect.
- [FEAT-LOOP-2026-0259/G1-CLOSE] A fix made between two closes proves nothing until its regression
  test is shown to fail without it. The re-close reverted each of #3817 and #3819 in a copy of the
  tree (drop the payload key; accept `int` allow entries) and read `FAILED` from the one test
  module; that mutation, not the green re-run, is what shows the follow-up's re-run condition holds.
