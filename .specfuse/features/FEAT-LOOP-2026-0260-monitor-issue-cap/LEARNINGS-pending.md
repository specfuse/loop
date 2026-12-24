<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0260

- [FEAT-LOOP-2026-0260/G1-CLOSE] A feature that rolls many items into one artifact needs a test that
  sizes the artifact against the platform's limit, written at plan time. The summary issue's body was
  tested at 25 entries; a 400-entry flood, the size of the incident that motivated the feature,
  makes the render raise, and the component then holds its watermark on every run. Nothing in the
  clauses or the units' criteria named a size, so no test could fail.
- [FEAT-LOOP-2026-0260/G1-CLOSE] A stub runner cannot tell whether the real service accepts what the
  code sends. `ROLLUP_LABEL` was passed to `gh issue create` with no `LABEL_REGISTRY` entry; every
  unit test was green and only the broad run caught it. A unit that introduces a new label, flag or
  CLI argument to an external tool should name where that tool's inputs are registered and test the
  registry, not only the stub's argv.
- [FEAT-LOOP-2026-0260/G1-CLOSE] Run mutation probes with `PYTHONDONTWRITEBYTECODE=1` (or clear
  `__pycache__`) in the scratch copy. Restoring a mutated file within the same second as it was
  compiled can leave a stale `.pyc` that makes a caught mutation look like a survivor; two false
  survivors in this close vanished on the clean re-run.
- [FEAT-LOOP-2026-0260/G1-CLOSE] A test that checks a limit against the code's own constant does not
  test the limit. The pages test asserts `len(body) <= ROLLUP_BODY_LIMIT`, so changing the constant
  from 65536 to 70000 left every test green. When a clause names a platform limit as a number, the
  test should assert against that number written out, and import the constant only to size the input.
- [FEAT-LOOP-2026-0260/G1-CLOSE] A clause that names a token another tool prints (`ERROR:`, a header,
  an exit code) must be checked at plan time by running that tool once on a bad input and quoting its
  real output. Clause 6 promised an `ERROR:` the linter never prints; the unit test asserted only the
  finding string, so it passed, and the mismatch surfaced two closes later as a judge-lowered
  `not_met`. A test that drives the tool's own `main()` and asserts the header and exit code is what
  pins such a clause.
- [FEAT-LOOP-2026-0260/G1-CLOSE] A re-armed close must end with its own `verdict:` written in the unit's
  frontmatter, and the re-arm must not leave the previous judge-lowered one there. The third close measured
  every clause met and the judge agreed, but the stale `verdict: not_met` stood and recorded
  `close_verdict: not_met` against a `met` judge. Check the frontmatter's `verdict:` as the last step, after
  `specfuse lint --closing`, because the lint reports an absent verdict but not a stale one.
