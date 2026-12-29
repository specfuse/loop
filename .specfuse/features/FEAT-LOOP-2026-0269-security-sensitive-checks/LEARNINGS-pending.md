<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0269

- [FEAT-LOOP-2026-0269/G1-CLOSE] A test that asserts what a redacted output omits does not pin what
  it still holds. The sensitive issue's tests plant row text, a signature and a context value and
  assert they are absent, but no fixture carried a target, an instance or a `Where`, so dropping the
  target line or adding `Instances` back stayed green. For an "omit X, keep Y" clause, one fixture
  should populate every field the clause names and assert the kept ones as well as the dropped ones.
- [FEAT-LOOP-2026-0269/G1-CLOSE] A fixture with one finding and one value cannot show a "once per run"
  or an "X is not Y" rule: reading visibility per finding and treating `INTERNAL` as public both
  survived. Give a once-per-run clause two findings, and a value-set clause one case for each value.
