```result
status: complete
summary: Wrote the G1 close — RETROSPECTIVE.md with a per-clause test map, measurements, probes, not-verified list and cost analysis, plus FOLLOW-UPS.md, LEARNINGS-pending.md, two changelog fragments citing #3729 and criteria states. Lint --closing reports CLOSING-READY.
forward_note: Operator should read FOLLOW-UPS.md (3 proof gaps) and the clause 6 caveat — T05 evidence is undated and doesn't quote the unittest line.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0256-a-new-resource-pressure-check-type-in-mo.md
  - changelog.d/FEAT-LOOP-2026-0256-design-for-diagnosis-gains-the-rule-a-co.md
acceptance_criteria:
  - text: "RESTROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in the three named modules."
    met: true
    evidence: "RETROSPECTIVE.md 'Per clause' table; grep for skip over the three modules finds only the word 'skipped' in test_resource_pressure.py lines 105 and 114."
  - text: "Its '## What the loop did NOT verify' names a real OOM kill (PLAN.md post-merge checklist) and, if T05's evidence says skipped or failed, clause 6."
    met: true
    evidence: "First bullet is the real OOM kill; second bullet names clause 6 because the T05 evidence is undated and does not quote the test line."
  - text: "Each consumer-visible change has one changelog entry written with changelog_fragments add, citing #3729."
    met: true
    evidence: "Two fragments in changelog.d/ tracing FEAT-LOOP-2026-0256 (check type with three classes and four keys; runtime-metrics rule), each ending (#3729); changelog_fragments check exit 0."
  - text: "RETROSPECTIVE.md has a '## Cost analysis' reconciling spend against planned_cost_usd and events.jsonl."
    met: true
    evidence: "Per-unit table from task_completed events 32, 65, 97, 133, 165: 1.85 actual vs 25.00 planned; gate budget 31.00."
  - text: "specfuse lint --closing exits 0 before this unit reports complete."
    met: true
    evidence: "python3 .specfuse/scripts/lint_plan.py <feature dir> --closing printed CLOSING-READY, exit 0; leak_scan.py --all clean."
```
