<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0261

- [FEAT-LOOP-2026-0261/G1-CLOSE] A test that hands the consumer a pre-built record never tests the
  producer. Here the judge side was probed to death, and the `verify()` block that writes the
  record (command, exit code, tree key) survived four substitutions because every judge test fed
  `last_gate_results` by hand or stubbed `verify`. When a feature adds a producer and a consumer of
  one record, one WU criterion should name a test that goes through the producer.
- [FEAT-LOOP-2026-0261/G1-CLOSE] "Byte-identical to HEAD" needs a stored HEAD text. A test that
  strips the new blocks from its own output and compares the rest cannot see a change to the
  shared text. Read the real HEAD output once with `git show main:<file>` loaded as a sibling module
  in a copy of the tree, and put the result in the test.
