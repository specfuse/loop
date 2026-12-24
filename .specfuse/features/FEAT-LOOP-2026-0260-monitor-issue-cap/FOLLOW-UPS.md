<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0260

None of these makes a clause `not_met`: each is a proof gap or a limit beyond the clauses, found with
the unmodified code behaving as the clause says (`GATE-01.md`, "How a mutation probe counts").

### A summary of several hundred fingerprints cannot be written (limit past clause 1 and 3)

**Tracked as #3827.**

**Discharged by clause 7 (T04) in this close; nothing to do.** `LargeOverflowFitsTest`,
`PagesUpdatedTest` and `ClosedPageReleasesOnlyItsOwnTest` (`tests/test_monitor_issue_cap_pages.py`)
pass, the pages module run alone gives `OK`, and a measurement of the 410-fingerprint run shows two
page bodies of 64,580 and 42,229 characters. The issue can be closed once this feature merges.

**Criterion (clause 3, verbatim):** "A second run finding the same 15 overflow fingerprints again
edits the open summary issue once (no new summary), with their counts increased and last-seen
updated". No clause covered the summary's size until clause 7.

**Evidence (first close, now superseded):** `_render_rollup_body` with 400 entries raised
`RuntimeError: summary meta for web-api is 73368 characters, too large for one GitHub issue body
(65536)`. After T04, `record_rollup` splits the entries over pages and the same flood is written.

**Re-run condition:** met; none.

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

### The 65,536 bound in the pages test is the code's own constant (proof gap, clause 7)

**Tracked as #3832.**

**Criterion (clause 7, verbatim):** "every summary body the run writes is at most 65,536
characters".

**Evidence:** probe in a scratch copy: `ROLLUP_BODY_LIMIT = 65536` changed to `70000` in
`specfuse/monitor/issues.py`; the four `tests.test_monitor_issue_cap*` modules exit 0, `OK`.
`LargeOverflowFitsTest` imports the constant and asserts `len(body) <= ROLLUP_BODY_LIMIT`, so raising
the constant raises the bound the test checks. The unmodified code uses 65,536 and its largest
measured page is 64,580 characters, so it behaves as the clause says.

**Re-run condition:** a test that asserts against the literal `65536`; the probe then fails.

### Page titles and numbers are not asserted, and renumber when a page closes (proof gap and wording, clause 7)

**Tracked as #3833.**

**Criterion (clause 7, verbatim):** "writes them across as many summary issues ("pages") as GitHub's
65,536-character body limit needs".

**Evidence:** probe in a scratch copy: the created page's title loses `(page N)`; the four modules
exit 0, `OK` (the body's `(page 2)` is asserted, the title's is not). Read in the code only: a page is
numbered by its place among the open pages (`index + 1` in `record_rollup`), so when page 1 closes the
old page 2 is rewritten with `(page 1)` in its body while its title still reads page 2, and a new page
created after it is titled with a number another open page's body also carries. Cosmetic: fingerprints
are held and released correctly.

**Re-run condition:** a test asserting a created page's title carries its page number, and a decision
on whether an edit should keep the page's original number (a number stored in the meta) or the
labels should stop claiming one.

### Clause 6 (no per-criterion ID; covered by T03#2)

**Tracked as #3834.**

Clause 6 says `lint_monitoring` "reports an `ERROR:` naming the component" for a bad `issue_cap`. It doesn't. The linter has no `ERROR:` output anywhere. A bad value becomes a finding string, `component '<label>': 'issue_cap' must be an integer >= 1, got ...`, which the linter prints under a `FAIL - N finding(s):` header.

`IssueCapLintTest` only asserts that the finding names the component and `issue_cap`. It never checks for an `ERROR:` marker, so the T03#2 pass doesn't cover that wording. I did not run the linter on a bad config; the sandbox blocked creating a temp file.

The close's own report says the same: "the linter has no `ERROR:` prefix for any key", and it files the wording gap as #3831. Read literally, the clause isn't demonstrably true on this tree.

- command: `grep -n "ERROR" specfuse/loop/lint_monitoring.py`
- exit: 1 (no match)

The other criteria held when I re-ran their oracles:

- The four `tests.test_monitor_issue_cap*` modules each ended `OK`: 7, 8, 5 and 4 tests. The shell didn't capture exit codes, so those rest on the `OK` lines.
- The `diff` of the two `monitoring.yml.example` copies exited 0.
- The `diff` of the two `monitoring-schema.md` copies exited 0.
