<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Lessons staged for promotion — FEAT-LOOP-2026-0255

`autonomy_default: auto`, so `FEAT-LOOP-2026-0255/G1-CLOSE` may not append to
`.specfuse/LEARNINGS.md` directly (`assert_learnings_staged_under_auto`).

## Entries

- [FEAT-LOOP-2026-0255/T01] A gate's `feature_oracle` that names a test module a later unit
  creates fails the first unit's attempt. Either the walking-skeleton unit's body says to create
  a skipped placeholder for every module the oracle names, or the oracle names only what it makes.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A unit that adds a module under `specfuse/loop/` must also
  classify it in `arm_eval.py` and run `tests.test_judge_path_registry` (`runs_tests:`). Narrow
  selection did not pick that test up, so it surfaced only at the broad run.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A clause listing "prints what it would change" or "every clause
  has a test class" needs an acceptance criterion per item in some unit. Here the unit criteria
  covered less than the gate clauses, every unit passed, and the gap surfaced only at close.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A test class existing for a clause does not show each of its
  sentences is proven: a negative rule ("X is not one") can pass because another rule already
  excludes the fixture. Removing each stated behaviour from a temporary copy and re-running the
  oracle finds these in seconds; do it in the first close, so one follow-up round gets them all.
