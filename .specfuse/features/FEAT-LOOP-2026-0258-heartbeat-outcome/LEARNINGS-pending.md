<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0258

- [FEAT-LOOP-2026-0258/G1-CLOSE] A clause worded "older than" or "earlier than" needs a test case
  at equality. Here both comparisons were correct and replacing either strict operator with the
  inclusive one failed no test.
- [FEAT-LOOP-2026-0258/G1-CLOSE] A human unit that installs packages into the project's `.venv`
  for a live check should remove them before resuming the driver: a test that asserts an optional
  SDK is absent failed the broad run, and the same tree passed on the next one.
