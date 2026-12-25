```result
status: complete
summary: Closed gate 2. RETROSPECTIVE.md's Gate 2 section re-measures all 20 criteria (pass), answers both load-bearing questions as No (pinned test byte-identical since T04; no existing STATUS.json key or event field changed, read from the driver's pinned builds), reports the re-run ETA backtest, reconciles cost from events.jsonl, answers or carries all 7 open questions, and lists 7 deferred checks. Three lessons promoted, three changelog fragments written, closing lint exits 0. Found live: while an attempt runs, halt_at says blocked/needs_person and eta is null. Carried to gate 3 as Finding 1.
files_changed:
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/RETROSPECTIVE.md
  - .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02-CRITERIA.md
  - .specfuse/LEARNINGS.md
  - changelog.d/FEAT-LOOP-2026-0262-status-json-now-carries-plan-the-entered.md
  - changelog.d/FEAT-LOOP-2026-0262-status-json-now-carries-halt-at-where-th.md
  - changelog.d/FEAT-LOOP-2026-0262-status-json-now-carries-eta-mid-seconds.md
acceptance_criteria:
  - text: "RETROSPECTIVE.md ## Gate 2: what each DoD clause proved; did a pinned decision change; did an existing key or field change meaning"
    met: true
    evidence: "DoD table, clauses 1-5. Pinned file: modified 21:19:20Z inside T04's passing attempt; absent from every later attempt's files_touched; sha256 b8f53d7c...1db9; 18 tests OK. Pin diff 48e200ff vs working tree: 15 loop.py lines removed, all decision expressions replaced by stop_rules calls; no event payload built or changed; progress.py's old lines intact apart from the import line; serial byte oracle green. Both answers No, so no escalation."
  - text: "ETA backtest re-measured and copied from T07's notes"
    met: true
    evidence: "python3 scripts/eta_backtest.py exit 0: 618 points (T07 617), median 0.88, P25 0.56, P75 1.45 (T07 1.46), coverage 50%, wall_seconds insufficient n=3 (T07 n=2). ETA_LOW/HIGH 0.56/1.46 against the hub's 0.66/1.44."
  - text: "## Cost analysis reconciled against planned_cost_usd and events.jsonl"
    met: true
    evidence: "Per-unit table from attempt_outcome events: T04 1.4920 (task_completed understates it at 0.537), T05 2.1811, T06 1.0583, T07 0.9343; total 5.6658 of 14.50. Gate 1 settled at 6.9417. Wall-clock split and failure-class breakdown included."
  - text: "Deferred-verification list"
    met: true
    evidence: "'What the loop did NOT verify': 7 items, each with reason and where it gets checked (halt_at mid-attempt, T04 notes halves, operator commit diffs, test_run_progress edits, cross-gate next stop, batch slowdown, live eta accuracy)."
  - text: "Each GATE-02 open question answered or carried to gate 3 by name"
    met: true
    evidence: "Q3, Q6, Q7 answered. Q1, Q2, Q4, Q5 carried to gate 3 by name."
  - text: "Durable rules promoted; changelog fragments for plan, halt_at, eta"
    met: true
    evidence: "3 LEARNINGS entries under G2-CLOSE-INTERMEDIATE. 3 fragments; changelog_fragments check exit 0. The halt_at fragment states what it does not predict and the in_progress known issue."
  - text: "specfuse lint --closing exits 0"
    met: true
    evidence: "CLOSING-READY, exit 0. plan-lint (plannext gate set) exit 0. The narrow tier selects no tests for this unit."
notes: |
  Live defect, not an escalation trigger. Backend.set_wu(status=in_progress) refreshes the outlook, and stop_rules counts only pending/ready as dispatchable. So for every attempt halt_at reads kind: blocked, needs_person: true, and eta is null. Reproduced with progress._compute_outlook(loop.progress_outlook_inputs(...)). No driver decision is affected and no pin is red.
  TestObservable.test_clause (test_parallel_dispatch_oracle) failed 4 of 9 runs at load average 26-95. T06#6 passed on its third run; T07#5 passed serially. It passed in both broad runs.
  No git command was run. The driver diff came from the driver's pin directories on disk.
forward_note: G2-PLAN must draft a gate 3 unit that fixes halt_at/eta during an attempt (an in_progress unit counts as will-pass), with an oracle that samples STATUS.json inside a stub session and fails on today's tree. Gate 3's stop notifications depend on it. Also: list tests.test_judge_path_registry and tests.test_caller_check_ratchet in runs_tests of any unit adding a module or public driver function; give the first unit every module the feature_oracle imports, as a skipped placeholder; measure TestObservable.test_clause on the pre-gate-2 driver against this one.
```
