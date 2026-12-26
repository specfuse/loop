```result
status: complete
summary: Re-closed G1. I re-ran the feature oracle and the three module-list oracles fresh, and all passed. I rewrote RETROSPECTIVE.md so clause 6 rests on the operator's recorded live run. The close lint now exits 0.
forward_note: Judge should treat clause 6 as resting on the operator's live-run.txt (dated 2026-12-26T00:18:19Z, one test ok, exit 0). I read it but could not re-run it, because no workspace is available here. T05's frontmatter evidence is still the old undated sentence, and that edit belongs to a human. FOLLOW-UPS.md entries T05#1 and T05#2 (#3846, #3847) are marked superseded and can be closed. The three proof-gap follow-ups (#3843-#3845) are unchanged.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0256-resource-pressure/WU-90-gate-1-close.md
acceptance_criteria:
  - text: "RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in the three named modules."
    met: true
    evidence: "The 'Per clause' table maps all six clauses to test classes. grep -nE 'skip|Skip' over the three modules returned only the word 'skipped' at tests/test_resource_pressure.py lines 105 and 114. No unittest.skip, skipIf, skipUnless or skipTest."
  - text: "Its '## What the loop did NOT verify' names a real OOM kill and, if T05's evidence says the live class was skipped or failed, clause 6."
    met: true
    evidence: "First bullet is the real OOM kill (PLAN.md post-merge checklist). Second bullet is clause 6: the live class skips in this session, so it rests on the operator's recorded run, which I read but did not re-observe. T05's evidence did not say skipped or failed, so the bullet is kept for that reason."
  - text: "Each consumer-visible change has one changelog entry written with changelog_fragments add, citing #3729."
    met: true
    evidence: "Two fragments from the first close are in changelog.d/ (the check type with its three classes and four keys; the runtime-metrics rule), both tracing FEAT-LOOP-2026-0256 and ending (#3729). I added no duplicates. python3 -m specfuse.loop.changelog_fragments check exited 0."
  - text: "RETROSPECTIVE.md has a '## Cost analysis' reconciling spend against planned_cost_usd and events.jsonl."
    met: true
    evidence: "Per-unit table from task_completed events: 1.85 for T01-T04 and T06, plus 1.53 for the first close run (event 351). That is 3.38 before this run, against 25.00 planned and a 31.00 gate budget. This run's cost is not recorded yet."
  - text: "specfuse lint --closing exits 0 before this unit reports complete."
    met: true
    evidence: "python3 .specfuse/scripts/lint_plan.py <feature dir> --closing printed CLOSING-READY, exit 0, after I added a learning to LEARNINGS-pending.md and set verdict: met in the WU frontmatter (it had flagged close-b and close-d). leak_scan.py --all was clean. The installed `specfuse lint --closing` needs a feature_dir argument and measures the pipx build, so I used the repo script."
```
