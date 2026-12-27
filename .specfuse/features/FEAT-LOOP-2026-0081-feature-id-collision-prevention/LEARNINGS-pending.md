<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0081

- [FEAT-LOOP-2026-0081/G1-CLOSE] A test named for a failure mode can pass because of an earlier
  mechanism, not the new code. `test_unreadable_roadmap_returns_finding_not_exception` passes on the
  `_lint_roadmap_impl` early return that predates the feature; the new check never runs in it. When a
  criterion says "the new check does X on bad input", the test should reach the new check (an
  unreadable `PLAN.md` here), and the close should run the bad input against the new code to see.
- [FEAT-LOOP-2026-0081/G1-CLOSE] A mutation probe script that edits source by string replacement can
  fail for a reason of its own (an undefined name in the replacement) and look like a caught
  mutation. Check that a "caught" row fails on an assertion, not on a `NameError`, before counting it.
- [FEAT-LOOP-2026-0081/G1-CLOSE] A fake runner that ignores its argument list pins the call's
  presence but not its shape. For a feature that shells out to another tool, either assert the argv
  or put a live run in `PLAN.md`'s post-merge checklist, and say in the close that the fake was
  written from the plan.
