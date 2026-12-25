```result
status: complete
summary: Gate 3 terminal close. Fresh re-runs all green: feature_oracle 83 tests OK with no skips, 243 tests across the other criterion modules OK. T08's positive control re-run here on the pre-fix next_stop (fails with kind blocked). Pinned-test SHA unchanged. Driver diff read from the pinned builds: no key or event field renamed; the one meaning change is the allowed halt_at.units_left. Live STATUS.json read three times: halt_at kind done with units_left 1, eta non-null and counting down. ETA backtest re-run. T12's under-0.3 s branch re-measured with 10 consecutive passes plus a serial control. H1/H2 listed as not verified. Advisory verdict met.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-03-CRITERIA.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-90-gate-3-close.md
  - .specfuse/LEARNINGS.md
  - changelog.d/FEAT-LOOP-2026-0262-new-escalation-event-command-in-specfuse.md
  - changelog.d/FEAT-LOOP-2026-0262-specfuse-loop-watch-json-prints-one-comp.md
  - changelog.d/FEAT-LOOP-2026-0262-under-herdr-with-no-controlling-terminal.md
  - changelog.d/FEAT-LOOP-2026-0262-status-json-now-carries-halt-at-where-th.md
acceptance_criteria:
  - text: "## Gate 3 section: per-criterion proof, handoff item 7 shipped as a documented hc run command (not a relaunch) with T11's reasons, H1/H2 recorded or listed as not verified"
    met: true
    evidence: "RETROSPECTIVE.md ## Gate 3, the Per-criterion oracles table (19 rows), and the 'Herdr: how handoff item 7 shipped' subsection. H1 and H2 are both 'not verified': no observation is recorded anywhere."
  - text: "## Cost analysis reconciled against planned_cost_usd and events.jsonl"
    met: true
    evidence: "Unit actuals from attempt_outcome events: $6.0918 against $17.00 planned (cost_budget_usd 27.00). Gate 2 settled at $14.4110. Feature total $27.4446 of $70.00. Includes a failure-class breakdown."
  - text: "Deferred-verification list names every criterion not verified in-loop, or the explicit nothing line"
    met: true
    evidence: "### Deferred verification: all 19 GATE-03 criteria were verified in-loop; the list names H1 and H2."
  - text: "CHANGELOG Unreleased says what a coordinator can rely on from gate 3"
    met: true
    evidence: "Three changelog_fragments add entries (event_command, --watch --json, Herdr hint/hc run) and gate 2's halt_at fragment corrected; changelog_fragments check exits 0."
  - text: "Pinned decisions and STATUS.json/event-field changes answered from the driver diff"
    met: true
    evidence: "SHA-256 b8f53d7c…1db9 before and after. Driver diff from pin f3cca254 to pin c3bdd14d, which equals the working tree: one documented change (units_left counts the running unit), no payload field changed, no verdict path reads progress_events."
  - text: "Live STATUS.json reading (halt_at not blocked, non-null eta) and eta_backtest re-run"
    met: true
    evidence: "Three reads (23:28:39, 23:30:30, 23:35:30 UTC): halt_at {gate 3, kind done, units_left 1, needs_person false}; eta mid 2147.2 then 2027.5 then 1727.0, samples 15. Backtest: 625 points, median 0.89, quartiles 0.57/1.42, wall_seconds insufficient (n=10)."
  - text: "Names T12's branch and the numbers"
    met: true
    evidence: "Under-0.3 s branch. T12's docstring gives 0.014 s; re-measured here at 0.016-0.019 s (mean 0.0174) over 5 runs at load 5.9-6.2, plus 5 more consecutive passes. The serial-batch control errors with BrokenBarrierError."
  - text: "specfuse lint --closing exits 0"
    met: true
    evidence: "python3 -m specfuse.loop.lint_plan <feature_dir> --closing -> CLOSING-READY, exit 0. The plannext gate (lint_plan.py) also exits 0."
notes: |
  Driver defect found (Finding 1 in the retrospective). judge.build_bundle and lint_closing's close-n check both slice the FIRST "Measurements" heading in RETROSPECTIVE.md. For a multi-gate feature that is gate 1's section, and at ### level the slice also stops before the feature_oracle line. My first --closing run failed close-n with the gate 3 verdict line present. Worked around without touching specfuse/: gate 1 and 2 headings renamed to "Gate N measurements", gate 3's written as "## Measurements" with no line inside it starting with ** (the slice ends there too). Confirmed slice_wu_section now returns gate 3's section. The durable fix in specfuse/ is for the operator to file; other multi-gate terminal judges may have received gate 1 evidence.
  Neither escalation trigger fired: no pinned decision changed, and no verdict path reads what this feature writes.
  T12's result block has no notes or table (criterion 1's "notes carries the table" part). I re-measured instead; recorded under "did NOT verify" 2 and promoted as a lesson.
  Gate 2's halt_at fragment had a "Known issue" sentence that gate 3 fixed before release. I corrected the sentence in place rather than adding a fixed entry for a defect that never shipped.
  The scripts I used are under /tmp/claude/g3m and are not committed. Tests that drive loop.run() ran unsandboxed. No git command was run, and HEAD is unchanged at 495649b8.
  The eta's accuracy against the outcome can only be read after this attempt ends: compare attempt_outcome.duration_seconds with 2147 s (range 1202-3135).
```
