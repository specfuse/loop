```result
status: complete
summary: next_stop now treats in_progress units as dispatched-and-passing (counted in units_left), so halt_at/eta stay right mid-attempt; driver-facing functions unchanged; gate 3 oracle module created.
forward_note: tests/test_progress_push_contract.py exists with TestEventCommand/TestWatchJson/TestHerdrWithoutTty skipped by owner (T09/T10/T11) — each owner removes its own skip.
files_changed:
  - specfuse/loop/stop_rules.py
  - tests/test_progress_push_contract.py
  - tests/test_stop_rules.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
acceptance_criteria:
  - text: "Sampled during an attempt: TestHaltAtDuringAttempt drives loop.run() on write_three_gate_feature (review) seeded with seed_completions; stub session reads work/STATUS.json in-session; halt_at {gate 2, gate_end, arms_next false, needs_person true}, units_left = units not yet done (running included), non-null eta with eta.to 'gate 2'; plan shows running unit in_progress."
    met: true
    evidence: "tests.test_progress_push_contract.TestHaltAtDuringAttempt.test_halt_at_and_eta_sampled_inside_each_attempt passes (seed_completions(fdir, 5); samples during T11 expect units_left 2, during T12 expect 1; asserts eta not None, eta.to == 'gate 2', plan unit status in_progress)."
  - text: "It fails on today's tree (notes quotes the assertion)."
    met: true
    evidence: "Run before the next_stop edit: AssertionError: {'gate': 2, 'kind': 'blocked', 'arms_next': None, 'needs_person': True} != {'gate': 2, 'kind': 'gate_end', 'arms_next': False, 'needs_person': True} : sampled during T11"
  - text: "No driver decision moved: test_halt_decisions_pinned passes unedited (SHA before/after); test_stop_rules gains in_progress counted+passing, in_progress with blocked_human dependent still blocked, ready_units/blocked_stop still exclude in_progress."
    met: true
    evidence: "SHA-256 b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9 before and after; new TestNextStopWithRunningUnits: test_running_unit_is_counted_and_passes, test_running_unit_does_not_hide_a_real_block, test_driver_view_still_excludes_running_units (plus budget-brake and no-mutation tests). Pinned suite green."
  - text: "A batch: next_stop with two in_progress units reports gate_end with both counted."
    met: true
    evidence: "test_parallel_batch_of_running_units and test_only_running_units_left in tests/test_stop_rules.py."
notes: |
  AC2: TestHaltAtDuringAttempt run against next_stop before the edit failed at tests/test_progress_push_contract.py:71 with
  "AssertionError: {'gate': 2, 'kind': 'blocked', 'arms_next': None, 'needs_person': True} != {'gate': 2, 'kind': 'gate_end', 'arms_next': False, 'needs_person': True} : sampled during T11".
  AC3: tests/test_halt_decisions_pinned.py SHA-256 before = b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9, after = b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9.
  Confirmed `grep -n "stop_rules\.next_stop" specfuse/loop/loop.py` prints nothing before editing.
  Fix: before the walk, next_stop marks each in_progress unit DONE and appends it to `dispatched`, with no pre_dispatch_stop (P3/P4 were checked when the driver dispatched it). Added module constant IN_PROGRESS; DISPATCHABLE, ready_units, blocked_stop, pre_dispatch_stop, loop.py and progress.py are untouched.
  units_left doc updated in docs/status-file.md; packaged copy refreshed via scripts/sync-scaffold.sh.
  Narrow tier: ruff, changelog_fragments check, agent-policy lint, event_type_gate, roadmap_link_gate, arm_sweep_gate, lint_monitoring all rc 0; narrow tests (halt_decisions_pinned, progress_push_contract, scaffold_data_in_sync, status_contract, status_plan_contract, stop_rules) ran 127 tests, OK (skipped=3). The WU's verification command covers the same modules.
```
