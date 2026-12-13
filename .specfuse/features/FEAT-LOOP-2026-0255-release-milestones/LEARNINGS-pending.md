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
- [FEAT-LOOP-2026-0255/G1-CLOSE] A mutation probe gets "them all" only if it is built from every
  qualifier in each clause ("first-parent", "open", "each", "all reasons"), not only from every
  rule. Here a third close still found untested qualifiers after two rounds of follow-ups.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A stub that returns the same data whatever the query asks cannot
  prove a filter in the query; assert the recorded call, or have the stub apply the filter.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A definition of done saying "every clause is proven by a test"
  has no stopping point unless it says at what grain. State the grain (per clause, or per
  qualifier) when drafting the gate.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A fixture where the target is the first section, the only folder
  or major version 0 cannot prove that the code selects it. Put a decoy before the target.
- [FEAT-LOOP-2026-0255/G1-CLOSE] Tests that call `main()` in-process prove nothing about a clause
  naming `python3 -m <module>`: the `__main__` block and the exit status need one subprocess test.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A unit asked to record a table "in the RESULT notes" leaves no
  auditable record: `events.jsonl` did not keep it. Ask for a file the unit commits.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A definition of done written as "then A; then B" needs a test of
  each later step under each branch of the earlier condition (nothing shipped but the milestone
  exists; no milestone open but the files are still written). Every round of tests here covered the
  steps on the main path only.
- [FEAT-LOOP-2026-0255/G1-CLOSE] Use the project's real shapes in fixtures. A release name of
  `widget` could not show that `specfuse-loop`, with its hyphen, is matched.
- [FEAT-LOOP-2026-0255/G1-CLOSE] Mutation probing cannot find behaviour the code never had. Also
  compare each clause sentence with the real output, subject by subject ("the comment and the
  description ... link"). Five closes missed a link absent from one of the two.
- [FEAT-LOOP-2026-0255/G1-CLOSE] A criterion asking a test to assert X "in the comment and
  description" passed with a test asserting a description without X. Green tests do not show that
  a test-only unit asserted what its criterion names.
- [FEAT-LOOP-2026-0255/G1-CLOSE] When narrowing a clause to "what an existing test asserts", break
  each narrowed sentence once before recording the decision. "An existing milestone keeps its
  description" had a test for a separate rewrite and none for one folded into the closing PATCH.
