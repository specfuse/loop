<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0256

- [FEAT-LOOP-2026-0256/G1-CLOSE] A "documents the check" clause needs a test that names what it expects the
  doc to say. The doc test compared check types only, so stripping the three failure classes and four keys
  from both copies left it green. When a clause says a doc names specific things, assert those strings in
  every copy of the doc, not only that the section exists.
- [FEAT-LOOP-2026-0256/G1-CLOSE] A rule that gives examples can trip a rule-file denylist that only the broad
  run reads. T04's section named an exporter product; `test_design_for_diagnosis_rule` failed in the broad run,
  not in T04's narrow tier. A unit that edits a rule file should list that rule's own test module in its
  verification, so the narrow tier sees the denylist.
- [FEAT-LOOP-2026-0256/G1-CLOSE] A broad-run timeout reads like a test failure in the escalation: the
  `tests` gate showed the driver's `#207` signature and `coverage` showed `no_gate_marker`, though no test
  failed and the log simply stops mid-run. A log with no `Ran N tests` line and no `FAIL:` line is a
  timeout; raise `timeout_seconds` rather than hunting a defect.
- [FEAT-LOOP-2026-0256/G1-CLOSE] A human unit that records a live-environment check needs the output, not a
  sentence. T05's first `evidence` ("Operation ran successfully with my az account") had no date, no test
  line and no query name, so the judge lowered a `met` close to `not_met`; a file holding the date, commit,
  command, `ok` line and exit code settled it on re-close. Put that checklist in the human unit's acceptance
  criteria, and have the operator paste the unittest output into `evidence` or a file it names.
