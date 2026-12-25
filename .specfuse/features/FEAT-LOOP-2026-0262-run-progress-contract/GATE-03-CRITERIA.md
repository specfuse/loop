### T08#1

- **criterion:** **Sampled during an attempt.** `TestHaltAtDuringAttempt` drives `loop.run()` on
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestHaltAtDuringAttempt)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#2

- **criterion:** **It fails on today's tree.** The result block's `notes` says that AC1's test was run
- **oracle:** python3 /tmp/claude/g3m/t08_old_next_stop.py  (TestHaltAtDuringAttempt with pre-T08 next_stop from pin f3cca254: 1 failure, kind blocked; expected red)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#3

- **criterion:** **No driver decision moved.** `tests/test_halt_decisions_pinned.py` passes unedited (its
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  &&  shasum -a 256 tests/test_halt_decisions_pinned.py  &&  python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (TestNextStopWithRunningUnits)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#4

- **criterion:** **A batch.** A `next_stop` unit test with two units `in_progress` at once (a parallel batch)
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (test_parallel_batch_of_running_units, test_only_running_units_left)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T09#1

- **criterion:** **Every event through the real driver.** `TestEventCommand` (skip removed) drives
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestEventCommand)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#2

- **criterion:** **`halt_at`, not a copy.** On `unit_started` and `gate_reached`, the `SPECFUSE_HALT_*` and
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestEventCommand: halt_at comparison, patched next_stop, AST scan + positive control)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#3

- **criterion:** **Never fails, never slows** (`tests/test_progress_events.py`, unit-level, with a fake
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_progress_events)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#4

- **criterion:** **Validation.** `validate_agent_policy` accepts a string `escalation.event_command` and
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_agent_policy_schema, tests.test_agent_policy_key_ownership)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#5

- **criterion:** **Existing behaviour unchanged.** `tests/test_run_progress.py` (incl.
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_run_progress, tests.test_notify; neither in any gate 3 attempt's files_touched)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T10#1

- **criterion:** **Live, through a real run.** `TestWatchJson` (skip removed) starts `specfuse-loop --watch
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestWatchJson.test_live_through_a_real_run)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#2

- **criterion:** **No line per beat.** With a status file rewritten ten times where only `updated_at`,
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestWatchJson.test_no_line_per_beat)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#3

- **criterion:** **Stale.** A status file not rewritten for more than `_STALE_INTERVALS × heartbeat_seconds`
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestWatchJson.test_stale_then_fresh)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#4

- **criterion:** **Errors.** `--json` without `--watch` exits 2 with a message naming `--watch`; no status
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestWatchJson exit-1/exit-2 tests)  &&  python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_run_progress TestWatch, unedited)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T11#1

- **criterion:** `TestHerdrWithoutTty` (skip removed): with `HC_TERMINAL_ID` set and an opener that raises
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestHerdrWithoutTty, 4 tests)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T11#2

- **criterion:** The doc section exists with the command, the three flags, the three ways to read the outcome
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_scaffold_data_in_sync)  &&  grep of docs/concepts/running-under-herdr.md for hc run, --bg/--name/--hold, H1/H2
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T11#3

- **criterion:** `tests/test_herdr.py`'s existing tests pass unedited; new tests for the hint may be added.
- **oracle:** python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b  (tests.test_herdr; file mtime 2026-12-20, in no gate 3 attempt's files_touched)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T12#1

- **criterion:** `notes` carries the measurement table (five runs, load average, the four numbers) and names
- **oracle:** python3 /tmp/claude/g3m/measure_t12.py  (five runs of TestObservable.test_clause with wrapped bookkeeping; re-measured by this close)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py

### T12#2

- **criterion:** Under the < 0.3 s branch: `TestObservable` passes ten consecutive runs on this machine,
- **oracle:** python3 /tmp/claude/g3m/measure_t12.py  &&  python3 /tmp/claude/g3m/observable_x5_and_control.py  (10 consecutive test_clause passes; forced-serial control errors)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py

### T12#3

- **criterion:** `TestDocumentedKeys` asserts `batch_sessions` and `stop_reason` as above, and passes; with a
- **oracle:** python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b  (TestDocumentedKeys, 10 tests incl. positive control)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `495649b8159776568e84e9397a465252aecf21bf`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py
