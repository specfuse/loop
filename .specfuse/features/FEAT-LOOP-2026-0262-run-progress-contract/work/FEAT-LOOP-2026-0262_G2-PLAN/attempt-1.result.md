```result
status: complete
summary: Drafted gate 3 (T08 halt_at fix during an attempt, T09 escalation.event_command, T10 --watch --json, T11 documented hc run command + stderr hint, T12 test_clause measurement + gate 1 doc reverse direction) as draft units in PLAN.md's graph before G3-CLOSE, gave GATE-03.md its Definition of done, feature_oracle and budget, and wrote GATE-03-REVIEW.md.
forward_note: T08 must land before T09 (notifications copy halt_at); at arming the operator must acknowledge the escalation.event_command spelling, planned_cost_usd 50 vs 67, and run Herdr checks H1/H2 before or at G3-CLOSE.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/PLAN.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-03.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-03-REVIEW.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-08-halt-at-during-an-attempt.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-09-event-command.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-10-watch-json.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-11-herdr-without-a-tty.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-12-batch-bookkeeping-and-doc-keys.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-90-gate-3-close.md
acceptance_criteria:
  - text: Gate 3's substantive work units are drafted into PLAN.md's graph before G3-CLOSE, written as status draft files, G3-CLOSE's depends_on is updated, and GATE-03.md gets its Definition of done and feature_oracle.
    met: true
    evidence: PLAN.md gate 3 lists T08-T12 (linear chain) then G3-CLOSE depending on T08-T12; WU-08..WU-12 all `status: draft`; GATE-03.md front matter has feature_oracle (tests.test_progress_push_contract + gate 1/2 modules) and cost_budget_usd 27.00, body has a 5-clause Definition of done.
  - text: GATE-03-REVIEW.md is written (it names gate 3, the gate being drafted), including an "if you check only three things" block.
    met: true
    evidence: GATE-03-REVIEW.md title "Gate 3 review — ..."; "## If you check only three things" section with three items; skeleton-stub marker removed.
  - text: The drafted units honour what gate 2 fixed — a gate reached or stop notification that reports where the run stops next reads halt_at (or calls stop_rules); it does not derive the stop again.
    met: true
    evidence: T09 context ("copied from the run's current halt_at"; progress_events.py imports nothing from stop_rules, compares no status literal), T09 AC2 (env equals STATUS.json halt_at at same moment; monkeypatched next_stop moves SPECFUSE_HALT_KIND; AST scan with positive control); T09 depends on T08, which fixes halt_at during an attempt.
  - text: The unit for item 7 picks between a driver relaunch through hc run and a documented command (PLAN decision 4), and says why; the open question of whether the parent tab rolls up a sub-terminal's blocked state is carried as a named check.
    met: true
    evidence: WU-11 "The choice — document the command; do not relaunch the driver" with four reasons; named checks H1 (roll-up) and H2 (after exit) in WU-11 and GATE-03.md; G3-CLOSE criterion 1 records them.
  - text: Open questions carried forward from gate 2 are named explicitly.
    met: true
    evidence: GATE-03.md "Open questions carried forward" items 1-6 name gate 2's wall_seconds, next-person's-turn, unforeseeable stops (answered by T09), doc reverse direction (T12), test_clause flake (T12), live eta accuracy; plus new 7-8 (H1/H2, policy key spelling).
  - text: Verification — specfuse lint .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract exits 0.
    met: true
    evidence: `specfuse lint` printed "OK — ... is structurally valid", rc=0 (installed build); checkout `python3 .specfuse/scripts/lint_plan.py` (the plannext plan-lint gate) rc=0. Remaining WARNs advisory (cost delta 50 vs 67 flagged for operator, ceremony proportionality kept by PLAN decision 1, produces_driver_helper false positives on Do-not-touch mentions of loop.py).
```
