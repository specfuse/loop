<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0271

- [FEAT-LOOP-2026-0271/G1-CLOSE] A rule that says "settled" must be checked against every commit point
  the code has, at plan time, not at the unit that implements it. Decision 1 named one marker and one
  write; T02 found two paths (`undeclared_driver_edit` commits while the unit stays in flight; four sites
  stamp before the terminal outcome exists) that the rule did not survive, and the plan was amended after
  a blocked attempt. When a plan says a value is "stamped with the effect", list each call site of the
  writer and what is still pending at it.
- [FEAT-LOOP-2026-0271/G1-CLOSE] A feature that adds a field to a doc or a prompt should run the tests
  that read that doc or prompt's shape, not only the tests it writes. The broad run failed four tests in
  three modules no unit selected: a template line ceiling, a table-pattern test over the outcome
  taxonomy, and a test that read every bullet to the end of the close prompt. A unit that adds a table
  to `docs/methodology.md`, a line to `WU.template.md` or a section to a close prompt should name the
  contract tests over those files in `runs_tests:`.
- [FEAT-LOOP-2026-0271/G1-CLOSE] A feature measuring how the driver records something is run by a driver
  built before the feature, so its own `events.jsonl` cannot exercise the new path: no attempt here ran
  under a build with `usage_partial`, and none hit a dead process. Say so in the plan's post-merge
  checklist and keep the real-run checks there, rather than letting an all-green invariant on the
  feature's own events read as evidence for the new code.
