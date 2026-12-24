<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0260

None of these makes a clause `not_met`: each is a proof gap or a cosmetic limit beyond the clauses,
found with the unmodified code behaving as the clause says (`GATE-01.md`, "How a mutation probe
counts"). The first three entries are discharged by this feature and need no work; the rest are open.

### A summary of several hundred fingerprints cannot be written (discharged by clause 7)

**Tracked as #3827.**

**Discharged: nothing to do.** `LargeOverflowFitsTest`, `PagesUpdatedTest` and
`ClosedPageReleasesOnlyItsOwnTest` (`tests/test_monitor_issue_cap_pages.py`) pass and the pages module
run alone gives `OK` (exit 0 in the fourth close). The 410-fingerprint run writes two page bodies of
64,580 and 42,229 characters. The issue can be closed once this feature merges.

**Criterion (clause 7, verbatim):** "every summary body the run writes is at most 65,536 characters,
each of the 400 fingerprints is held by exactly one page".

**Evidence (first close, superseded):** `_render_rollup_body` with 400 entries raised `RuntimeError:
summary meta for web-api is 73368 characters, too large for one GitHub issue body (65536)`.

### Clause 6 said `ERROR:`; the linter prints `FAIL` (discharged by the reword)

**Tracked as #3831 and #3834.** Both are one defect: a drafting error in the clause, not in the code.

**Discharged: nothing to do.** Clause 6 now says the linter "prints its `FAIL` header with that finding
and exits 1". `IssueCapLintCliTest` (`tests/test_monitor_issue_cap_config.py`) runs `lint_monitoring.main()`
on a file with `issue_cap: 0` and asserts exit 1, `FAIL` in the output and exactly one `  - ` finding
naming `web` and `issue_cap`; a file with `issue_cap: 5` gives exit 0 and `OK`. Run by hand in the fourth
close on the same fixture: `FAIL — 1 finding(s):` / `  - component 'web': 'issue_cap' must be an integer
>= 1, got 0`, exit 1; with `5`, `OK — monitoring config is structurally valid (or absent).`, exit 0.
Probes the tests catch: `issue_cap < 1` relaxed to `< 0`, the bool exclusion removed, the key or the
component name dropped from the finding, the header changed, `return 1` changed to `return 0`.
Both issues can be closed once this feature merges.

### The 65,536 bound in the pages test was the code's own constant (discharged)

**Tracked as #3832.**

**Discharged: nothing to do.** `LargeOverflowFitsTest` now asserts `assertLessEqual(len(body), 65536)`
with the literal. Probe in a scratch copy: `ROLLUP_BODY_LIMIT = 65536` changed to `70000` in
`specfuse/monitor/issues.py` makes the four `tests.test_monitor_issue_cap*` modules exit 1. The issue
can be closed once this feature merges.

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
