```result
status: complete
summary: Drafted gate 2 (T04 pins, T05 stop_rules extraction, T06 plan/halt_at, T07 ETA + backtest, plus G2-CLOSE-INTERMEDIATE and G2-PLAN) as draft units in PLAN.md's graph, gave GATE-02.md its Definition of done and feature_oracle, and wrote GATE-02-REVIEW.md.
forward_note: One `specfuse run` process runs one gate and returns even after an auto-arm (main() calls run() once), so halt_at reports this run's stop plus arms_next/needs_person rather than the hub's cross-gate count; the operator must acknowledge the run_id text amendment, the broad tests ceiling, and PLAN planned_cost_usd (25 vs 50 planned) at review.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/PLAN.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02-REVIEW.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-05-extract-stop-rules.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-06-plan-and-halt-at.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-07-eta-and-backtest.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-90-gate-2-close-intermediate.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-91-gate-2-plan-next.md
acceptance_criteria:
  - text: Gate 2's substantive work units are drafted into PLAN.md's graph and written as status draft files, and GATE-02.md gets its feature_oracle proving plan, halt_at and eta.to on a three-gate fixture (gate 2 armed, gate 3 draft) match what the driver then does
    met: true
    evidence: PLAN.md gate 2 lists T04-T07, G2-CLOSE-INTERMEDIATE and G2-PLAN; each file has status draft; GATE-02.md feature_oracle "python3 -m unittest tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract -v -b", whose scenario is in DoD clause 3 and T06 AC1/AC2 (review = stop for review, arm nothing; auto positive control)
  - text: GATE-02-REVIEW.md is written, naming the gate being drafted, with an "if you check only three things" block
    met: true
    evidence: GATE-02-REVIEW.md headed "Gate 2 review", with an "If you check only three things" section and the skeleton stub marker removed
  - text: Drafted units honour PLAN decision 2 (pin first; extraction escalates on a pinned decision changed; no second copy of the rules)
    met: true
    evidence: T04 is tests only, with no dependencies; T05 depends on T04, its escalation trigger is "A pinned decision changed", and the pinned file is in its Do-not-touch and must stay byte-identical (AC1); T06 computes halt_at only from stop_rules.next_stop, with a monkeypatch test (AC3) and an escalation trigger for any missing decision
  - text: The ETA unit ports the hub's estimator, keeps the backtest in the repo, and its ACs require the re-measured range on this repo's events reported in the close
    met: true
    evidence: T07 ports the hub's unit_time/gaps/describe rules into specfuse/loop/eta.py and adds scripts/eta_backtest.py plus tests/test_eta.py; T07 AC3 requires the backtest output in its notes; G2-CLOSE-INTERMEDIATE AC2 re-runs it and reports it in the retrospective
  - text: Open questions carried forward are named explicitly, including whether wall_seconds should feed the ETA
    met: true
    evidence: GATE-02.md "Open questions carried forward" lists 7, of which 1 is wall_seconds; T07 measures it in its own backtest section and has an escalation trigger for it
  - text: specfuse lint on the feature folder exits 0
    met: true
    evidence: "`specfuse lint .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract` exit 0; the narrow plannext gate (`python3 .specfuse/scripts/lint_plan.py <feature>`) printed 'structurally valid' with exit 0 (advisory WARNs only: ceremony proportionality, PLAN cost total, produces re-declared on edited files)"
```
