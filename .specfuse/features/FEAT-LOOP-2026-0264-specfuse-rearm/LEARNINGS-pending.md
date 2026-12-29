<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0264

- [FEAT-LOOP-2026-0264/G1-CLOSE] When a later unit in the same module adds a refusal or a check,
  the earlier units' frozen test fixtures must already satisfy it. T02's refusal of a `done`
  implementation unit broke T01's `done` implementation fixture, and T03's lint after the write
  rejected T01 and T02's fixtures; each cost a blocked session and an operator re-arm. At plan time,
  list the rules the whole feature will add and build the first unit's fixtures to pass all of them
  (lint-clean, a re-armable type), or let the later unit own the fixture edit.
- [FEAT-LOOP-2026-0264/G1-CLOSE] "Written once" and "every other line unchanged" survive a mutation
  probe unless a test counts writes or compares the untouched lines. For a command whose point is a
  safe single write, assert both in the first unit (a `Path.write_text` call count and a byte
  comparison of the keys it does not set), not only the keys it changes.
