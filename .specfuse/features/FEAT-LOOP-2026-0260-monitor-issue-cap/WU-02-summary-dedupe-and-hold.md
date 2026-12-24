---
id: FEAT-LOOP-2026-0260/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
produces:
  - specfuse/monitor/cli.py
  - specfuse/monitor/issues.py
  - tests/test_monitor_issue_cap_summary.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T13:04:33.886022+00:00
duration_seconds: 198.733
cost_usd: 0.507472
input_tokens: 32
output_tokens: 18035
---

# T02 — one summary per component: found, updated, holding its fingerprints until closed

**Objective.** Later runs find the component's open summary issue and update it instead of
opening another; a fingerprint it lists stays there, even under the cap, until someone closes the
summary; a summary failure is a filing error that holds the watermark.

**Context.** `FEAT-LOOP-2026-0260/T02`; `GATE-01.md` clauses 3, 4 and 5; PLAN.md decisions 3, 4,
5 and 6 (operator decision 6A). Surfaces:
- `specfuse/monitor/issues.py`: `find_rollup_issue(component, repo, *, runner)` lists **open**
  issues labelled `ROLLUP_LABEL` and returns the one carrying the component's marker (oldest when
  several), with its parsed meta; a listing failure raises `FindingListingError` like
  `_list_findings`. `record_rollup` edits that issue's body (one `gh issue edit`) when it exists,
  merging entries: a held fingerprint's occurrences add up and last seen moves; a new one is
  appended.
- `specfuse/monitor/cli.py`: read the component's open summary once, before its findings; per
  finding apply PLAN.md decision 5's order (own issue, then held, then cap, then new entry);
  exit 1 only when a fingerprint was newly rolled up this run; a summary listing, create or edit
  error is reported on the component's line and sets the environment's watermark hold, as a
  `record_finding` error does (#3579).

**Acceptance criteria.**

1. Red, then green: `tests/test_monitor_issue_cap_summary.py` (new; classes
   `SummaryUpdatedTest`, `HeldWhileOpenTest`, `ReleasedWhenClosedTest`, `OwnIssueWinsTest`,
   `SummaryErrorHoldsWatermarkTest`) fails on HEAD before the code and passes after it, together
   with `tests.test_monitor_issue_cap` and `tests.test_monitor_one_issue_per_fingerprint`.
2. `SummaryUpdatedTest` (clause 3): a second run with the same 15 overflow fingerprints makes one
   `gh issue edit` on the summary and no `gh issue create`, the body shows increased counts and a
   later last seen, and the run exits 0.
3. `HeldWhileOpenTest` and `ReleasedWhenClosedTest` (clause 4): a held fingerprint under the cap
   is not filed on its own; with the summary closed (absent from the open listing) the overflow
   opens a new summary and a released fingerprint under the cap is created on its own.
4. `OwnIssueWinsTest` (clause 4): a fingerprint with an existing issue past the cap is updated
   through that issue and is not in the summary.
5. `SummaryErrorHoldsWatermarkTest` (clause 5): each of a failing listing, create and edit is
   reported, leaves the watermark file unchanged, and a second component still files.

**Do not touch.** `lint_monitoring.py`, examples and docs (T03); the per-finding `record_finding`
lookup and its throttle.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If the summary's meta would push its body past GitHub's 65,536-character
limit for a realistic flood (several hundred entries), keep the full list in the meta, cap the
rendered table, and say where in the RESULT; if even the meta cannot fit, block and describe it.
