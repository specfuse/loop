```result
status: complete
summary: Closed FEAT-LOOP-2026-0260 gate 1 — RETROSPECTIVE.md (per-clause proof, mutation probes, not-verified list, cost analysis), FOLLOW-UPS.md, LEARNINGS-pending.md, four changelog entries citing #3593, criteria states; lint --closing is CLOSING-READY.
forward_note: FOLLOW-UPS.md's first entry is a real limit — a summary of ~400 fingerprints raises on render and holds the watermark every run; #3592's flood sits at that size.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0260-monitor-issue-cap/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0260-specfuse-monitor-run-now-creates-at-most.md
  - changelog.d/FEAT-LOOP-2026-0260-findings-past-the-cap-go-into-one-open-m.md
  - changelog.d/FEAT-LOOP-2026-0260-a-component-s-run-summary-line-now-ends.md
  - changelog.d/FEAT-LOOP-2026-0260-new-optional-components-issue-cap-key-in.md
acceptance_criteria:
  - text: RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in the tests/test_monitor_issue_cap*.py modules.
    met: true
    evidence: "Per-clause table in RETROSPECTIVE.md; grep -nE skip over tests/test_monitor_issue_cap*.py exits 1 (no match); 23 tests OK."
  - text: Its ## What the loop did NOT verify names a real gh against GitHub, the summary body's size for several hundred fingerprints, and the post-merge check in PLAN.md.
    met: true
    evidence: "Section lists all three first, with the 300/400-entry render measurement behind the size item."
  - text: Each consumer-visible change has one changelog entry written with changelog_fragments add, citing #3593; the first says a run now creates at most 10 new issues per component by default.
    met: true
    evidence: "Four fragments under changelog.d/ (cap and default, summary issue and hold rule, rolled up text and exit 1, issue_cap key); changelog_fragments check exits 0."
  - text: RETROSPECTIVE.md has a ## Cost analysis reconciling spend against planned_cost_usd and events.jsonl.
    met: true
    evidence: "Table of planned vs actual per unit from the three attempt_outcome events (1.10 of 16.00 for T01-T03; plan total 21.00), close cost noted as not yet recorded."
  - text: specfuse lint --closing exits 0 before this unit reports complete.
    met: true
    evidence: "python3 .specfuse/scripts/lint_plan.py <feature dir> --closing prints CLOSING-READY, exit 0; plain lint_plan exit 0."
```
