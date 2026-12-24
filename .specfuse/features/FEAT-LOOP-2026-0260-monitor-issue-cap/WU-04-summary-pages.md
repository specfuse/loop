---
id: FEAT-LOOP-2026-0260/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/monitor/issues.py
  - specfuse/monitor/cli.py
  - tests/test_monitor_issue_cap_pages.py
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T16:48:55.042104+00:00
duration_seconds: 108.128
cost_usd: 0.629501
input_tokens: 46
output_tokens: 14633
---

# T04 — a summary that outgrows one issue body continues on another page

**Objective.** A component whose held fingerprints no longer fit one GitHub issue body keeps
them all, across as many summary issues ("pages") as it needs, so a flood the size of #3592's
(336 fingerprints) is written and the watermark advances (#3827).

**Context.** `FEAT-LOOP-2026-0260/T04`; `GATE-01.md` clause 7; PLAN.md decision 11 (operator
decision 2026-12-24: several summary pages per component). Today `_render_rollup_body`
(`specfuse/monitor/issues.py`) puts every held fingerprint in one meta block: 300 render at
64,499 characters and 400 raise `RuntimeError: summary meta ... too large for one GitHub issue
body (65536)`. The CLI treats that as a summary error, so the watermark is held on every run, the
summary is never written, and up to `issue_cap` individual issues are still created each run.

Shape of the change:
- **Pages.** Every page is an ordinary open issue labelled `ROLLUP_LABEL` and carrying the
  component's existing `<!-- specfuse:finding-rollup component=<name> -->` marker, plus its own
  meta block listing only the fingerprints that page holds. A fingerprint is held by at most one
  page. Pages are ordered by issue number; the body (and a created page's title) states its page
  number, e.g. `(page 2)`.
- **Reading.** The component's open pages are read once per run (one listing, as today). The
  held set is the union of every open page's fingerprints. A listing failure raises
  `FindingListingError` as today.
- **Writing.** A held fingerprint's entry is updated in the page that holds it. New entries fill
  the last open page while its body stays under the limit (keep a fixed margin under
  `ROLLUP_BODY_LIMIT`, and keep the capped rendered table); the rest open new pages, each filled
  the same way. A run writes each page at most once (one `gh issue edit` or one
  `gh issue create`), and a page none of this run's entries touch is not edited. The component's
  summary line names the pages written, e.g. `rolled up 400 (summary #12, #13)`.
- **Release.** A closed page is absent from the open listing, so only its fingerprints are
  released; other pages keep theirs (decision 6A, per page).
- An entry too large to fit even an empty page (it cannot happen with the 120-character title
  cap, but must not loop) is a summary error, reported as today.

**Acceptance criteria.**

1. Red, then green: `tests/test_monitor_issue_cap_pages.py` (new; classes
   `LargeOverflowFitsTest`, `PagesUpdatedTest`, `ClosedPageReleasesOnlyItsOwnTest`) fails on HEAD
   before the code and passes after it, together with `tests.test_monitor_issue_cap`,
   `tests.test_monitor_issue_cap_summary`, `tests.test_monitor_issue_cap_config` and
   `tests.test_monitor_one_issue_per_fingerprint`, none of those four modules edited.
2. `LargeOverflowFitsTest`: one component, 410 new fingerprints, default cap. The run creates 10
   finding issues and at least two summary issues; every summary body it writes is at most
   65,536 characters; the union of the written pages' meta blocks holds exactly the 400 overflow
   fingerprints with none in two pages; the run exits 1 and the environment's watermark file is
   rewritten to the run's `now`.
3. `PagesUpdatedTest`: a second run seeing the same 400 overflow fingerprints, with the first
   run's pages served as open summary issues, makes no `gh issue create`, edits each page at most
   once, shows increased occurrence counts, and exits 0. A second run where only fingerprints held
   by page 1 recur edits page 1 only.
4. `ClosedPageReleasesOnlyItsOwnTest`: with page 1 absent from the open listing, a fingerprint
   page 1 held that recurs under the cap gets its own issue, and a fingerprint page 2 holds is
   updated in page 2 and not filed on its own.
5. `docs/concepts/monitoring-schema.md` says a component's summary continues on further pages
   once one issue body is full and that closing a page releases only that page's fingerprints;
   `specfuse/loop/data/docs/concepts/monitoring-schema.md` is byte-identical to it.

**Do not touch.** `lint_monitoring.py`, the `issue_cap` key, the examples, `labels.py` (the label
is already registered), the per-finding `record_finding` lookup and its throttle, and the four
existing test modules named in criterion 1.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If keeping the existing tests unedited forces behaviour a clause in
`GATE-01.md` contradicts, block and name the test and clause.
