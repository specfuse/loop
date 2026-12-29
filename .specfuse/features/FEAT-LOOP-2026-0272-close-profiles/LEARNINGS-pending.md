<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0272

- [FEAT-LOOP-2026-0272/G1-CLOSE] When a feature adds a per-entry field whose default keeps the old
  behaviour, the default is the backward-compatibility claim and needs its own test. `profiles`
  defaults to both profiles, so "`full` is today's list" and "`light` keeps everything but the lesson"
  rest on every entry that does not name the field. The units tested the entries that change
  (close-b, close-intermediate-b, close-p); changing the default argument of `requirements_for`, or
  dropping any of eight untouched requirements under `light`, left all 64 tests green. Pin the whole
  list per mode with one table-driven test over the registry, not one assertion per changed entry.
- [FEAT-LOOP-2026-0272/G1-CLOSE] Two refusals in a row hide each other when every fixture trips the
  first. `maybe_auto_close_plan_next` refuses a standalone feature as `not_adopted` and again as
  `close_profile_not_light`; every standalone fixture resolved to `full`, so removing the first stayed
  green, and every off-plan fixture was refused by the profile before the predicate ran. For each
  refusal in a chain, build one fixture that passes all the others (a standalone feature with an
  explicit `close_profile: light`; a gate on plan by the signal that the predicate still refuses).
