<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0260

None of these makes a clause `not_met`: each is a proof gap or a limit beyond the clauses, found with
the unmodified code behaving as the clause says (`GATE-01.md`, "How a mutation probe counts").

### A summary of several hundred fingerprints cannot be written (limit past clause 1 and 3)

**Tracked as #3827.**

**Criterion (clause 3, verbatim):** "A second run finding the same 15 overflow fingerprints again
edits the open summary issue once (no new summary), with their counts increased and last-seen
updated". No clause or test covers the summary's size.

**Evidence:** a scratch call to `_render_rollup_body` (`specfuse/monitor/issues.py`) with sha256
fingerprints and 60-character titles: 300 entries render at 64,499 characters; 400 raise
`RuntimeError: summary meta for web-api is 73368 characters, too large for one GitHub issue body
(65536)`. #3592's flood was 336 fingerprints for one component, so a flood of that size is at or
past the limit. The error is caught as a summary error, so the component's environment holds its
watermark on every run and the summary is never written.

**Re-run condition:** a test that rolls up more entries than fit (for example 400) and asserts a
chosen outcome (a second summary, a truncated list that still advances the watermark, or a
reported refusal), plus a decision on which. The 120-character title cap in the meta lowers the
limit for long titles.

### Closed summary is not exercised by a closed row (proof gap, clause 4)

**Tracked as #3828.**

**Criterion (clause 4, verbatim):** "With the summary closed, the next run's overflow opens a new
summary".

**Evidence:** probe in a scratch copy: `find_rollup_issue` with its `state == "OPEN"` filter
removed; `tests.test_monitor_issue_cap`, `_summary` and `_config`: exit 0, `OK`. The tests model a
closed summary as an empty listing (`summaries=[]`), so the filter and the `--state open`
argument are never asserted.

**Re-run condition:** a test whose listing returns a `CLOSED` summary row carrying the marker and
asserts a new summary is opened; the probe then fails.

### Summary entry's last-seen and first-seen columns are not asserted (proof gap, clauses 1 and 3)

**Tracked as #3829.**

**Criterion (clause 1 and 3, verbatim):** "lists the other 15 with title, occurrence count and
first-seen time" and "last-seen updated".

**Evidence:** two probes in a scratch copy, each exit 0 with `OK`: `merge_rollup_entries` no longer
moving a held entry's `last_seen`, and the table row's first-seen cell emptied. The
tests assert the occurrence count and that the run's time appears in the body, which the
`**Last updated:**` line supplies.

**Re-run condition:** assertions on a table row's first-seen cell after the first run and on the
same fingerprint's last-seen cell after the second.

### A dry run with a configured cap is not tested (proof gap, clause 6)

**Tracked as #3830.**

**Criterion (clause 6, verbatim):** "A dry run reports per component how many findings would be
created and how many rolled up, with no `gh` call."

**Evidence:** probe in a scratch copy: the dry-run branch ignores `components[].issue_cap` (uses
the default); all three modules exit 0 with `OK`. `DryRunReportsCapTest` uses the default cap only.

**Re-run condition:** a dry-run case with `issue_cap: 3` asserting `would create 3, would roll up 22`.

### Clause 6 says `ERROR:`; the linter prints no such token (wording)

**Tracked as #3831.**

**Criterion (clause 6, verbatim):** "reports an `ERROR:` naming the component for zero, a negative
number, a boolean or a non-integer".

**Evidence:** `specfuse/loop/lint_monitoring.py` appends `component '<name>': 'issue_cap' must be an
integer >= 1, got <value>` and prints it under `FAIL — N finding(s):`, exit 1, as it does for every
other component key; the module has no `ERROR:` prefix anywhere. `IssueCapLintTest` asserts the
component name and the key appear in the finding, not the prefix. The behaviour matches the other keys.

**Re-run condition:** the clause is reworded to the linter's convention, or the linter gains an
`ERROR:` prefix for all findings (a separate change); either way the test asserts what is chosen.
