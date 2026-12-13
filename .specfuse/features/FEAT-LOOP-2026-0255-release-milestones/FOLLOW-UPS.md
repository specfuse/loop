<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0255

A proof gap with correct code (`GATE-01.md`, "How a mutation probe counts"). The two gaps the
sixth close found are already tracked (#3752, #3753) and are not repeated here.

### No test fails when closing a milestone also rewrites its description (clause 4)

**Tracked as #3756.**

**Criterion (verbatim).** "the description of a milestone the run creates names `release_name` (a
milestone that already exists keeps its own)"

**Evidence.** In a copy of the tree, adding
`"-f", f"description=Issues shipped in {name} {version}."` to the `state=closed` PATCH in
`apply_release` leaves both test modules of the feature oracle passing (132 tests, exit 0). The
unmodified code keeps the description: with an open `v0.2.0` described `hand written`, a run of
`0.2.0` exits 0 and leaves it `hand written`.

**Re-run condition.** A test in `tests/test_release_milestone.py` runs a release over an existing
open `vX.Y.Z` milestone with its own description, asserts the description is unchanged afterwards,
and fails under the substitution above (the stub must apply the PATCH fields, or the test must
assert the recorded arguments).
