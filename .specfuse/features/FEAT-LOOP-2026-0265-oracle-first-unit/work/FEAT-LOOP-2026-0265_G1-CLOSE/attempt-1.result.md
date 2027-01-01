```result
status: complete
summary: Closed FEAT-LOOP-2026-0265 with verdict met (advisory). All five clauses have a test class, and the feature oracle passes (12 tests). The T04 probe found 0 oracle-reach lines in 120 folders, and `lint_plan --arming` on this feature exits 0. Six of the nine flag-scope rows have no test, and one changelog entry citing #3839 is written.
forward_note: Six flag-scope rows have no test at their call site: `rearm`, `ids`, fix-unit insertion, the plan-next hook event, `--closing` and `verify()`. I read the code against each and it agrees. These are recorded as three proof gaps in FOLLOW-UPS.md and do not make the verdict not_met. The first broad run failed on tests/test_no_pytest_subprocess.py, which flags `-m pytest` in fixture strings and which no unit's `runs_tests:` named. That is why the close ran under full instead of light, and the lesson is in LEARNINGS-pending.md.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0265-specfuse-lint-now-warns-for-a-gate-whose.md
acceptance_criteria:
  - text: "1. RETROSPECTIVE.md records the test class per clause, that no unittest.skip survives, and the test (or 'asserted by no test') per flag-scope row."
    met: true
    evidence: "RETROSPECTIVE.md 'Per clause' and 'Flag-scope table' sections. `grep -n skip tests/test_oracle_reach*.py` shows no skip decorator or call on a test. The one `@unittest.skip` is at test_oracle_reach_source_scan.py:105, inside a fixture string the test writes to disk. The six oracle-reach modules ran 67 tests, OK."
  - text: "2. Measurements re-runs T04's probe over every folder and records `--arming` exit 0."
    met: true
    evidence: "`lint_plan` over the 120 folders under .specfuse/features/ printed 0 oracle-reach lines. `python3 -m specfuse.loop.lint_plan --arming .specfuse/features/FEAT-LOOP-2026-0265-oracle-first-unit` exit 0."
  - text: "3. 'What the loop did NOT verify' names a real /arm-gate --arming run, a real auto arm withheld, and each PLAN.md decision-23 limit."
    met: true
    evidence: "RETROSPECTIVE.md section 'What the loop did NOT verify' lists both post-merge checklist items, each decision-23 limit plus the decision-8 red-case limit, no mutation probes, and the unexplained `coverage` failure."
  - text: "4. One changelog entry via changelog_fragments add, citing #3839."
    met: true
    evidence: "changelog.d/FEAT-LOOP-2026-0265-specfuse-lint-now-warns-for-a-gate-whose.md written with `add --class added --trace FEAT-LOOP-2026-0265`. `changelog_fragments check` exit 0."
  - text: "5. Cost analysis reconciles spend against planned_cost_usd and events.jsonl; `specfuse lint --closing` exits 0."
    met: true
    evidence: "Spend on the five units is $2.2719 against $12.50 planned (17.50 feature total); the unit-level `attempt_outcome` and `task_completed` costs agree. Close and judge spend are not yet recorded. `lint_plan <folder> --closing` prints CLOSING-READY, exit 0."
```
