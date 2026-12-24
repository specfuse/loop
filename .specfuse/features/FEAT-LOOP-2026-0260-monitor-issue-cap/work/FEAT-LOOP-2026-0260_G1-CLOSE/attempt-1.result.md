```result
status: complete
summary: G1-CLOSE re-run for FEAT-LOOP-2026-0260; all 7 clauses (incl. new clause 7, pages) hold, #3827 discharged, changelog fragments updated, lint closing passes.
forward_note: Two new proof gaps (65,536 bound compared to the code's own constant; page title/number not asserted and renumbers after a page closes) are in FOLLOW-UPS.md; #3828-#3831 remain open and unchanged.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/LEARNINGS-pending.md
  - changelog.d/FEAT-LOOP-2026-0260-findings-past-the-cap-go-into-one-open-m.md
  - changelog.d/FEAT-LOOP-2026-0260-a-component-s-run-summary-line-now-ends.md
acceptance_criteria:
  - text: RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in tests/test_monitor_issue_cap*.py
    met: true
    evidence: "Per-clause table covers clauses 1-7 with their test classes. 27 tests pass across the four feature modules plus test_monitor_one_issue_per_fingerprint. `grep -nE skip tests/test_monitor_issue_cap*.py` exits 1 with no match."
  - text: "`## What the loop did NOT verify` names real gh, GitHub acceptance of a near-limit page, and the PLAN.md post-merge check"
    met: true
    evidence: "Section lists all three, plus the exit-1 consumer effect, two environments in one run, page renumbering, the red halves, and the broad tier."
  - text: One changelog entry per consumer-visible change, citing #3593 (pages also #3827), first entry says at most 10 new issues per component by default
    met: true
    evidence: "Four existing fragments in changelog.d/. I edited the summary-issue fragment to describe pages and cite #3593, #3827, and the summary-line fragment to list several page numbers. `python3 -m specfuse.loop.changelog_fragments check` exits 0."
  - text: "`RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against planned_cost_usd and events.jsonl"
    met: true
    evidence: "Section present. Planned 25.00, spent 3.04 before this re-run, taken from attempt_outcome events 31, 63, 95, 256 and 220."
  - text: "`specfuse lint --closing` exits 0 before reporting complete"
    met: true
    evidence: "`python3 .specfuse/scripts/lint_plan.py <feature dir> --closing` prints CLOSING-READY, exit 0. It first flagged close-b (no learnings addition); I added one to LEARNINGS-pending.md."
```
