<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0257

- [FEAT-LOOP-2026-0257/G1-CLOSE] A mutation probe's text substitution must be scoped to the function under test.
  `str.replace(old, new, 1)` hit the first occurrence of `if window_end > reference:` and
  `is_bytes = isinstance(...)`, both of which also appear in earlier, unrelated functions of the same file, so
  the probe reported "survived" for code that is in fact tested. Slice the file at the function's `def` before
  replacing, assert the replacement changed the slice, and re-run any survivor by hand before recording a gap.
- [FEAT-LOOP-2026-0257/G1-CLOSE] Check the scratch copy's baseline before reading any probe result. The first
  run lacked `pyproject.toml` and an example file, so the baseline exited 1 and all 43 probes read "caught".
  A probe whose unmodified baseline is not exit 0 measures nothing.
- [FEAT-LOOP-2026-0257/G1-CLOSE] A guard behind the monitoring loader can be unreachable. The loader returns
  `-1` and `true` as strings, so lint guards against a negative integer or a boolean `ratio` cannot be
  exercised from a file and their mutants are equivalent. Say so in the probe table instead of listing them as
  proof gaps.
