<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0223

- [FEAT-LOOP-2026-0223/G1-CLOSE] A mutation-probe copy of the tree must run with
  `PYTHONDONTWRITEBYTECODE=1` and its `__pycache__` cleared. A same-length substitution (`return
  0.0` to `return 1.0`) applied and restored within one second left a stale `.pyc`, so later probes
  ran the wrong code: one test failed on the restored tree, and a probe that really survived was
  reported as caught. The first pass counted 1 survivor; the clean pass counted 7.
- [FEAT-LOOP-2026-0223/G1-CLOSE] A probe's `str.replace(old, new, 1)` hits the first occurrence of
  `old` in the file. A resolver for a new key copied from the existing one carried an identical
  line, so the "policy 0 is a cap" probe edited the token resolver and reported a false survivor.
  Anchor each substitution on a line only the target function has, and re-aim a survivor before
  recording it.
- [FEAT-LOOP-2026-0223/G1-CLOSE] A new CLI flag needs one test that enters through the entry point
  (`main(argv)`), not only the parser and the function it feeds. Here both halves had tests and
  deleting the line that joins them failed none.
- [FEAT-LOOP-2026-0223/G1-CLOSE] A feature that threads one new field through many return sites
  (`cost_usd` on every provider outcome) needs a case per outcome path, not per provider; five
  failure and superseded paths lost the field with no test failing.
