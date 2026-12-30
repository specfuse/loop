<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0266

Five follow-ups: four proof gaps and one test-hygiene defect. The unmodified code behaves as each
clause says, so under `GATE-01.md` ("How a mutation probe counts") none makes the verdict `not_met`;
each is recorded so a test can close it. Every probe id below is a row of `RETROSPECTIVE.md` "Mutation
probe": a substitution in a copy of the tree under which the six gate-1 test modules (39 tests) stayed
green.

### The close suite is not asserted absent before a `close-intermediate`, nor its record complete (clause 2)

**Tracked as #3955.**

**Criterion (verbatim).** "It does not run before a `close-intermediate`." and "writes `close_suite:`
(`tree`, `gate_set`, `ran_at`, `ok`, `failing`, `duration_seconds`)"

**Evidence.** Probe 9 deletes the `if wu.type != "close": return None` guard in
`pre_close_verification` so the close suite also runs before a `close-intermediate`; probe 25 drops the
`duration_seconds` line from `write_gate_close_suite`. Both leave the six modules green. Read against the
clause, the unmodified seat returns before the close suite for any unit that is not a `close`, and the
record carries all six fields. The flag-scope row "seat before a `close-intermediate`" has no test.

**Re-run condition.** A test calls `pre_close_verification` with a `close-intermediate` unit on a fixture
that declares a counter `tier: close` gate and asserts the counter is unchanged and no `close_suite:`
block or event is written; `CloseSuiteEndToEndTest` also asserts the record's `ok`, `failing`,
`gate_set` and `duration_seconds`. Probes 9 and 25 then fail.

### A refused close gate and the printed brief are not asserted (clause 5)

**Tracked as #3956.**

**Criterion (verbatim).** "A gate the environment refused takes the `could_not_run` path." and "prints a
message carrying the six headings of `escalation._PART_HEADINGS`."

**Evidence.** Probe 26 sends the close suite's `could_not_run` branch to the generic
`close_suite_gate_failure` reason, and probe 29 removes the `print` of the brief; neither fails a test.
`RedCloseSuiteTest` reads the event's `message`, and `FormatCloseSuiteFailureTest` the formatter, so the
text is pinned but its printing and the refused-gate branch are not. The unmodified seat has both
branches (read in `pre_close_verification`).

**Re-run condition.** A test makes a close gate the environment refuses (the marker
`could_not_run` takes) and asserts `human_escalation` carries `reason: could_not_run`, and
`RedCloseSuiteTest` captures stdout and asserts the six headings in it. Probes 26 and 29 then fail. A
test for a `tier: close` gate whose `needs:` names a gate outside the close set (decision 10, read and run
by hand in the close) belongs with it.

### The judge's bundle is built with the records, and no test sees the call (clause 6)

**Tracked as #3957.**

**Criterion (verbatim).** "The judge's bundle carries the same facts under `## The driver's verification
runs`; with no records the judge prompt is byte-identical to HEAD's"

**Evidence.** Probe 28 passes `verification_runs=None` at the one call that builds the bundle in
`loop.py`; `JudgeBundleTest` builds the bundle itself and never goes through the driver, so the six
modules stay green. Running `_verification_record_lines` and `render_judge_prompt` on this feature shows
the section reaches the prompt, so the code is right today.

**Re-run condition.** A test drives the judge-dispatch function with `run_judge_session` stubbed to
capture the prompt and a gate file carrying a `broad_run:` record, and asserts the captured prompt
contains `## The driver's verification runs`; probe 28 then fails.

### `docs/status-file.md` naming the `close_suite` activity, and two labels, are not asserted (clause 7, decision 24)

**Tracked as #3958.**

**Criterion (verbatim).** "`docs/status-file.md` names the `close_suite` activity." and, from PLAN.md
decision 24, "The close suite's per-gate `gate_result` events carry `phase: close`."

**Evidence.** Probe 24 removes `close_suite` and its sentence from both copies of `status-file.md`;
`tests.test_status_contract` checks keys, not the values of `activity`, and `CloseSuiteActivityTest` checks
the constant, so nothing fails. Probe 12 labels the close suite's per-gate events `broad` and probe 13
wraps the seat in `set_run_activity("broad_run")`; neither fails. The doc, the phase label and the
activity are right in the unmodified tree (the two copies are identical).

**Re-run condition.** A test reads every value of `progress.ACTIVITIES` out of
`docs/status-file.md`'s `activity` row, `RedCloseSuiteTest` or `ReuseEventTest` asserts the close suite's
`gate_result` events carry `phase: close`, and `test_status_contract.test_call_sites_are_wrapped` gains
`wrapped["close_suite"]` containing `gate_close_suite_check`. Probes 12, 13 and 24 then fail.

### `test_probe_baseline_does_not_run_a_close_gate` leaves a file that fails every later run

**Tracked as #3959.**

**Criterion (verbatim).** "`probe_baseline` ... never run[s] one." (clause 1; the test that asserts it)

**Evidence.** `tests/test_close_suite_oracle.py` writes its counter at `root.parent /
"baseline-counter.txt"`, and `root.parent` is the shared temporary directory, not the fixture's own
cleaned-up one. When the code under test runs the gate (probe 4), the counter file is left behind and the
test then fails on every later run, whatever the code does, until someone deletes the file. In the close's
first probe pass it turned 17 probes that the test had nothing to do with into false "caught" results.
It cannot fail a green tree; it can mislead the next person who breaks `probe_baseline`.

**Re-run condition.** The counter lives in a `tempfile.TemporaryDirectory()` registered with
`addCleanup`, as the other cases in the module do; a second run after a failing first run is green once
the code is fixed.
