```result
status: complete
summary: Closed FEAT-LOOP-2026-0257 with advisory verdict `met`. The feature oracle passed fresh (42 tests, exit 0). Narrow modules passed (141 tests, one expected skip of the live class). No `unittest.skip` exists in the two named test modules. Clause 6 rests on the operator's recorded live run in `work/FEAT-LOOP-2026-0257_T04/live-run.txt`, which I read but did not re-run. I wrote RETROSPECTIVE.md (per-clause table, mutation probe, what the loop did not verify, cost analysis), FOLLOW-UPS.md, LEARNINGS-pending.md and one changelog fragment citing #3729.
forward_note: 5 proof gaps are in FOLLOW-UPS.md. None makes a clause not_met: the code is correct in each. The gaps are the default min_delta not isolated from the ratio, version median not separated from a mean, query join keys unasserted, a `Ti` quantity accepted by lint, and doc keys unasserted. Post-merge checklist still open (real regressing release and the role-instance join on the real consumer).
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0257-memory-regression/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0257-memory-regression/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0257-memory-regression/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0257-memory-regression/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0257-memory-regression/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0257-a-new-memory-regression-check-type-in-mo.md
acceptance_criteria:
  - "1 test class per clause recorded, no unittest.skip survives: met"
  - "2 What the loop did NOT verify names real regressing release, role-instance join, and clause 6 live parse: met"
  - "3 one changelog fragment via changelog_fragments add, cites #3729: met"
  - "4 Cost analysis reconciles 1.92 USD spent against planned 19.50 per unit plans and 20.00 plan: met"
  - "5 lint_plan.py --closing prints CLOSING-READY: met"
```
