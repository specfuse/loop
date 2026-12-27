<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0268

- [FEAT-LOOP-2026-0268/G1-CLOSE] A mutation probe that replaces the first occurrence of a term only
  makes a doc test look weak. Five rows on `docs/methodology.md` and the skill survived because the
  term occurs several times and one stayed; replacing every occurrence caught them. Replace all, or
  count the occurrences, before reading a survivor as a proof gap.
- [FEAT-LOOP-2026-0268/G1-CLOSE] A boundary in a comparison (`<=` against `<`) survives a test that
  uses a value one second away from it. The standing-reference tests put `revoked_at` and an
  attempt one second off T and `at` exactly on T. For each "before T" or "not after T" clause, one
  case should sit on T itself.
- [FEAT-LOOP-2026-0268/G1-CLOSE] A fake that exits 64 on a wrong argument shape pins the call
  without a real binary, but not the real binary's JSON or exit codes. When a feature resolves
  against another project's command, the real-command check belongs in `PLAN.md`'s post-merge
  checklist, and the close should say the fake was written from the plan.
