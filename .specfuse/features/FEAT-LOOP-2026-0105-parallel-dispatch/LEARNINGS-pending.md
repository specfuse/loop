<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Lessons staged for promotion — FEAT-LOOP-2026-0105

`autonomy_default: auto`, so `FEAT-LOOP-2026-0105/G1-CLOSE` may not append to
`.specfuse/LEARNINGS.md` directly (`assert_learnings_staged_under_auto`).

## Entries

- [FEAT-LOOP-2026-0105/G1-CLOSE] **A wall-clock assertion on a stubbed concurrent run needs a serial
  control on the same fixture, not a fixed bound.** The first oracle compared the batched run
  with `0.75 × the summed session times`. Start-up, worktree add/remove and the serial judge
  and squash path add a fixed overhead to both walls, so the bound failed under load (T08 saw
  4.502 s against a 4.5 s limit) while the code was right. T10 and T11 replaced it with a ratio
  against a serial run of the same fixture and lengthened the stub session to 5 s; the
  overhead cancels and the margin is wide (ratio about 0.44 at 5 s sessions). A new
  concurrency proof should be written as batched wall against serial wall from the start, with
  a forced-serial run (`accepts_cwd=False`) shown to fail it.

- [FEAT-LOOP-2026-0105/G1-CLOSE] **A new `attempt_outcome` value must be added to
  `NON_GUARD_OUTCOMES` in `tests/test_guard_refusal_failure_class.py` and to both methodology
  copies, and neither is in a unit's narrow selection.** T03 emitted
  `parallel_apply_conflict`; the registry test that every emitted outcome is either a guard or
  a named non-guard outcome only runs in the full suite. A unit that adds an outcome names that
  test, and `docs/methodology.md` with its shipped copy, in its criteria.

- [FEAT-LOOP-2026-0105/G1-CLOSE] **A feature whose units all edit `loop.py` cannot dogfood the
  feature it builds.** Decision 5(c) keeps every unit of this feature serial, so this
  repository's own `events.jsonl` holds no `parallel_batch` event and the speedup is
  evidenced only by the stubbed oracle. A feature that changes the dispatcher should say in
  its plan where the real measurement will come from (here the post-merge checklist) before
  its close is asked to report one.
