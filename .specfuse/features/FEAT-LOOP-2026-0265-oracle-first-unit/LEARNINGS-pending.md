<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0265

- [FEAT-LOOP-2026-0265/G1-CLOSE] A unit that writes test fixtures containing a command string another
  repository-wide guard scans for needs that guard in its `runs_tests:`. The oracle-reach tests pass a
  consumer's `python3 -m pytest …` oracle to the lint as text; `tests/test_no_pytest_subprocess.py`
  flags any literal containing `-m pytest`. All five units were green on their narrow tier, and the
  first broad run failed on that guard alone, which cost a reopened gate and a second 17-minute broad
  run. When a unit's tests embed `-m pytest`, a path under `tests/`, a denylisted token or an event type
  name as data, name the module that scans for it in the unit's `runs_tests:` at drafting time.
- [FEAT-LOOP-2026-0265/G1-CLOSE] A flag-scope table row that says "unchanged" is cheap to assert and
  worth asserting. Six of nine rows here (three callers of `lint()` that must keep the default, the
  plan-next hook event, `--closing`, `verify()`) had no test, because the units' tests drive the new
  path and the rows describe paths that must not move. One test per caller that calls it with a
  definite finding present and compares the returned list to the no-finding list would pin all three
  callers; a diff-based check (`git diff --stat` shows the file untouched) is the only evidence otherwise.
