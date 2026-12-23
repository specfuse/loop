```result
status: complete
summary: Closed FEAT-LOOP-2026-0223 gate 1 with an advisory `met` verdict; wrote the retrospective, five proof-gap follow-ups, four changelog fragments, updated criteria state, and staged learnings; `specfuse lint --closing` exits 0.
forward_note: Seven mutation survivors (five follow-ups) are proof gaps only; the main one is that no test drives `--max-cost-usd` through `main()`.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0223-an-agent-run-can-be-capped-in-dollars-bu.md
  - changelog.d/FEAT-LOOP-2026-0223-the-specfuse-agent-run-summary-prints-co.md
  - changelog.d/FEAT-LOOP-2026-0223-validate-agent-policy-no-longer-requires.md
  - changelog.d/FEAT-LOOP-2026-0223-derive-agent-policy-proposes-budgets-max.md
acceptance_criteria:
  - text: "RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in the four tests/test_cost_cap*.py modules."
    met: true
    evidence: "Per clause table in RETROSPECTIVE.md; grep for unittest.skip/skipTest/skipIf/skipUnless/@skip/expectedFailure over the four modules printed nothing (exit 1); -v run prints no skip."
  - text: "Its `## What the loop did NOT verify` names, at minimum, a real specfuse-agent run stopping on the dollar cap with real sessions."
    met: true
    evidence: "First bullet of that section in RETROSPECTIVE.md."
  - text: "Each consumer-visible change has one changelog entry written with changelog_fragments add, citing #3730."
    met: true
    evidence: "Four fragments under changelog.d/ created by `python3 -m specfuse.loop.changelog_fragments add`, each summary ending (#3730); `changelog_fragments check` exit 0."
  - text: "RETROSPECTIVE.md has a `## Cost analysis` reconciling spend against planned_cost_usd and events.jsonl."
    met: true
    evidence: "Cost analysis table: T01-T04 actual 1.32 of 14.50 planned, from attempt_outcome.cost_usd; 19.00 vs 19.50 planned-total discrepancy noted."
  - text: "`specfuse lint --closing` exits 0 before this unit reports complete."
    met: true
    evidence: "`specfuse lint --closing .specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap` exit 0, prints CLOSING-READY; plan-lint exit 0."
```
