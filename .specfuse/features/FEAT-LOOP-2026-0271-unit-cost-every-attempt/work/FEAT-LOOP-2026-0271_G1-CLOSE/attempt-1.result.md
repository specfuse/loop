```result
status: complete
summary: Closed FEAT-LOOP-2026-0271 with verdict met: RETROSPECTIVE.md maps each of the five clauses to its test class, all 20 criteria are re-measured and pass, and the invariant holds on all five units.
forward_note: No attempt of this feature ran under a driver with the usage_partial marker, and none hit a dead process, so the recovery and the marker are proved only on fixtures; PLAN.md's three post-merge checks stay open.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0271-unit-cost-every-attempt/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0271-a-unit-s-task-completed-now-carries-its.md
acceptance_criteria:
  - text: "RETROSPECTIVE.md records, for each clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in tests/test_unit_cost_oracle.py. Each row of the flag-scope table names the test that asserts it, or says no test asserts it."
    met: true
    evidence: "RETROSPECTIVE.md has a per-clause table and a 15-row flag-scope table. `grep -n -i skip` over the five feature test modules exits 1 (no match). `python3 -m unittest tests.test_unit_cost_oracle -v -b` exits 0: Ran 9 tests, OK."
  - text: "## Measurements checks the invariant on the feature's own events.jsonl per implementation unit, and records any usage_partial attempt in this gate, or that there were none."
    met: true
    evidence: "All five units hold. T01 0.553085, T02 1.741485 (0.494490 blocked + 1.246995 passed), T03 0.702717, T04 0.651896 and T05 0.376235 each equal task_completed.cumulative_cost_usd. 0 of 6 attempt_outcome events carry usage_partial. The marker did not exist in the build that ran any of them."
  - text: "## What the loop did NOT verify names a real killed driver process, a real envelope's modelUsage shape and the 2x factor, and each limit in PLAN.md decision 9 as a known limit."
    met: true
    evidence: "RETROSPECTIVE.md section 'What the loop did NOT verify' lists all of these, plus the unplanned-contract-change halt that records no attempt_outcome, which is outside decision 9 and filed as a follow-up."
  - text: "One changelog entry written with python3 -m specfuse.loop.changelog_fragments add, citing #3885."
    met: true
    evidence: "changelog.d/FEAT-LOOP-2026-0271-a-unit-s-task-completed-now-carries-its.md, class changed. Its trace is FEAT-LOOP-2026-0271 so close-k finds it, and the summary cites #3885. `changelog_fragments check` exits 0."
  - text: "RETROSPECTIVE.md has a ## Cost analysis reconciling spend against planned_cost_usd and events.jsonl; specfuse lint --closing exits 0."
    met: true
    evidence: "Units spent $4.03 against 13.50 planned. The feature plan is 18.50 and the close's own cost is not yet recorded. The section names 0 partial attempts. `python3 -m specfuse.loop.lint_plan <feature> --closing --just-closed-gate 1` printed CLOSING-READY, rc 0. I ran that module directly because `specfuse lint` would measure the installed build, not this checkout."
```
