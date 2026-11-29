<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Lessons staged for promotion — FEAT-LOOP-2026-0254

`autonomy_default: auto`, so `FEAT-LOOP-2026-0254/G1-CLOSE` may not append to
`.specfuse/LEARNINGS.md` directly (`assert_learnings_staged_under_auto`).

## Entries

- [FEAT-LOOP-2026-0254/G1-CLOSE] **A new public function or a new `subprocess` call trips
  suite-wide registry checks, not only a new module.** T04H was needed because the walking
  skeleton's criteria named those checks only for a new module (`PLAN.md` decision 7 read the
  earlier lesson that way, and added none). T04 left `resolve_narrow_test_selection` with no
  caller outside `tests/` (`test_caller_check_ratchet`), and T03 added a `subprocess.run`
  with no `env=` (`test_pin_marker_spawn_sites`). No unit's narrow selection included either
  module, so only the full suite ran them, and T05 found both only because its empty
  selection fell back. A unit that adds or orphans a public function, or adds a spawn, names
  both modules in its Verification.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A new `verification.yml` key needs a test that loads it
  from a file.** The driver reads YAML with its own strict parser (`_miniyaml`), whose keys
  must be plain names. Every path-keyed map test passed `cfg` to `verify()` as a dict, so 35
  tests were green while the shipped example could not load. For a new config shape, the
  walking skeleton writes the documented example to a file and reads it through
  `load_verification()`.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A limit found in a unit's summary needs an owner before
  the next unit dispatches.** T04's summary said the shipped parser cannot express path-like
  keys. T04 passed, T05 then documented those keys, and the broad run was clean. Passing
  gates do not carry a sentence of prose forward. A unit that finds its feature cannot work
  as specified ends `blocked`.
