```result
status: complete
summary: Closed FEAT-LOOP-2026-0259 with verdict not_met — clause 6's events.jsonl half is contradicted (permission_denials never reach attempt_outcome); other six clauses hold; 3 follow-ups, 6 changelog fragments, RETROSPECTIVE and criteria state written; lint --closing passes.
forward_note: emit_attempt_outcome drops usage["permission_denials"]; the fix is a small change there plus a test that reads the built event, not dispatch()'s return value.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/FOLLOW-UPS.md
  - .specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/LEARNINGS-pending.md
  - .specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/GATE-01-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/WU-90-gate-1-close.md
  - changelog.d/FEAT-LOOP-2026-0259-agent-sessions-no-longer-inherit-persona.md
  - changelog.d/FEAT-LOOP-2026-0259-the-packaged-agent-settings-json-example.md
  - changelog.d/FEAT-LOOP-2026-0259-a-bypass-opt-in-for-agent-sessions-rules.md
  - changelog.d/FEAT-LOOP-2026-0259-the-agent-run-summary-lists-the-calls-th.md
  - changelog.d/FEAT-LOOP-2026-0259-merge-posture-warning-for-rules-bugs-aut.md
  - changelog.d/FEAT-LOOP-2026-0259-the-feature-driver-an-agent-run-launches.md
acceptance_criteria:
  - text: RETROSPECTIVE.md records, per clause in GATE-01.md, the test class that proves it, and that no unittest.skip survives in the tests/test_session_profile*.py modules or tests/test_merge_posture.py.
    met: true
    evidence: "Per-clause table in RETROSPECTIVE.md; grep for skip markers over those modules returns no match; -v run piped to grep -ci skip prints 0."
  - text: "Its ## What the loop did NOT verify names a real claude session honouring the flags, a real gh api read of a protected branch, and the post-merge checklist items in PLAN.md."
    met: true
    evidence: "Section lists all three, plus the live envelope shape and the packaged allow list's sufficiency."
  - text: Each consumer-visible change has one changelog entry written with changelog_fragments add, citing #3642 (and #3643 for merge posture); the first says agent sessions no longer inherit personal permission settings.
    met: true
    evidence: "Six changelog.d/FEAT-LOOP-2026-0259-*.md fragments; `python3 -m specfuse.loop.changelog_fragments check` exit 0."
  - text: RETROSPECTIVE.md has a ## Cost analysis reconciling spend against planned_cost_usd and events.jsonl.
    met: true
    evidence: "Per-unit table from attempt_outcome events (2.35 USD before close/judge) against the 33.50 unit plans, with the 1.00 discrepancy against PLAN.md's 32.50 noted."
  - text: specfuse lint --closing exits 0 before this unit reports complete.
    met: true
    evidence: "python3 -m specfuse.loop.lint_plan <feature dir> --closing printed CLOSING-READY, exit 0."
```
