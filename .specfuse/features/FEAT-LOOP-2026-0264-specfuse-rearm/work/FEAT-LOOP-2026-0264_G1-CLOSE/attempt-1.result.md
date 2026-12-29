```result
status: complete
summary: Closed FEAT-LOOP-2026-0264 with RETROSPECTIVE.md, FOLLOW-UPS.md, a changelog fragment, per-criterion state and LEARNINGS-pending.md; all six clauses held and 21 of 23 mutation probes were caught.
forward_note: Add `specfuse rearm` to the umbrella's DELEGATED_COMMANDS after the loop release carries rearm.py (PLAN.md A1), then re-arm the next real halt through /unblock-wu to exercise the driver path.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0264-new-command-python3-m-specfuse-loop-rear.md
acceptance_criteria:
  - text: RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in tests/test_rearm_*.py.
    met: true
    evidence: Retro's "Per clause" table covers clauses 1–6 with test classes. `grep -n "unittest.skip\|skipIf\|skipUnless\|skipTest" tests/test_rearm_*.py` exits 1 with no match. The 49-test run over the six rearm and registry modules was OK with no skips.
  - text: "`## What the loop did NOT verify` names `specfuse rearm` through the umbrella's dispatch (PLAN.md A1) and a real halted unit re-armed through /unblock-wu and dispatched by the driver."
    met: true
    evidence: The first two bullets of that section name both, and it adds the skill-prose, judge-lowered-close and concurrency gaps.
  - text: One changelog entry written with `changelog_fragments add`, citing #3837.
    met: true
    evidence: "`changelog.d/FEAT-LOOP-2026-0264-new-command-python3-m-specfuse-loop-rear.md` (class added, trace FEAT-LOOP-2026-0264, summary ends `(#3837)`). `changelog_fragments check` exits 0. The trace is the FEAT id because close-k matches on it."
  - text: FOLLOW-UPS.md names the finalize_fix_unit_insertion history re-render (PLAN.md decision 8) as a follow-up to file.
    met: true
    evidence: First entry of FOLLOW-UPS.md. Three more follow-ups cover proof gaps (two surviving probes, an unasserted refusal message) and a stale skill sentence at SKILL.md:169.
  - text: RETROSPECTIVE.md has a `## Cost analysis` reconciling spend against planned_cost_usd and events.jsonl; `specfuse lint --closing` exits 0 before this unit reports complete.
    met: true
    evidence: Cost analysis sums attempt_outcome cost_usd to $2.7504 against $15.00 for the five units, $20.00 for the feature and the $5.00 close, which is not yet in events.jsonl. `main_closing` printed CLOSING-READY with exit 0 after close-b, close-d and close-k were fixed.
```
