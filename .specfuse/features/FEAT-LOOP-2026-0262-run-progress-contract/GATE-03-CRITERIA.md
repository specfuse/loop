### T08#1

- **criterion:** **Sampled during an attempt.** `TestHaltAtDuringAttempt` drives `loop.run()` on
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#2

- **criterion:** **It fails on today's tree.** The result block's `notes` says that AC1's test was run
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#3

- **criterion:** **No driver decision moved.** `tests/test_halt_decisions_pinned.py` passes unedited (its
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T08#4

- **criterion:** **A batch.** A `next_stop` unit test with two units `in_progress` at once (a parallel batch)
- **state:** `unverified`
- **covers:** specfuse/loop/stop_rules.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_stop_rules.py, tests/test_progress_push_contract.py

### T09#1

- **criterion:** **Every event through the real driver.** `TestEventCommand` (skip removed) drives
- **state:** `unverified`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#2

- **criterion:** **`halt_at`, not a copy.** On `unit_started` and `gate_reached`, the `SPECFUSE_HALT_*` and
- **state:** `unverified`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#3

- **criterion:** **Never fails, never slows** (`tests/test_progress_events.py`, unit-level, with a fake
- **state:** `unverified`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#4

- **criterion:** **Validation.** `validate_agent_policy` accepts a string `escalation.event_command` and
- **state:** `unverified`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T09#5

- **criterion:** **Existing behaviour unchanged.** `tests/test_run_progress.py` (incl.
- **state:** `unverified`
- **covers:** specfuse/loop/progress_events.py, specfuse/loop/progress.py, specfuse/loop/loop.py, specfuse/loop/agent_policy.py, specfuse/loop/arm_eval.py, .specfuse/agent-policy.yml.example, docs/status-file.md, specfuse/loop/data/docs/status-file.md, docs/getting-started.md, specfuse/loop/data/docs/getting-started.md, tests/test_progress_events.py, tests/test_progress_push_contract.py, tests/test_agent_policy_schema.py

### T10#1

- **criterion:** **Live, through a real run.** `TestWatchJson` (skip removed) starts `specfuse-loop --watch
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#2

- **criterion:** **No line per beat.** With a status file rewritten ten times where only `updated_at`,
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#3

- **criterion:** **Stale.** A status file not rewritten for more than `_STALE_INTERVALS × heartbeat_seconds`
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T10#4

- **criterion:** **Errors.** `--json` without `--watch` exits 2 with a message naming `--watch`; no status
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_progress_push_contract.py

### T11#1

- **criterion:** `TestHerdrWithoutTty` (skip removed): with `HC_TERMINAL_ID` set and an opener that raises
- **state:** `unverified`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T11#2

- **criterion:** The doc section exists with the command, the three flags, the three ways to read the outcome
- **state:** `unverified`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T11#3

- **criterion:** `tests/test_herdr.py`'s existing tests pass unedited; new tests for the hint may be added.
- **state:** `unverified`
- **covers:** specfuse/loop/herdr.py, docs/concepts/running-under-herdr.md, specfuse/loop/data/docs/concepts/running-under-herdr.md, tests/test_progress_push_contract.py

### T12#1

- **criterion:** `notes` carries the measurement table (five runs, load average, the four numbers) and names
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py

### T12#2

- **criterion:** Under the < 0.3 s branch: `TestObservable` passes ten consecutive runs on this machine,
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py

### T12#3

- **criterion:** `TestDocumentedKeys` asserts `batch_sessions` and `stop_reason` as above, and passes; with a
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py, tests/test_status_contract.py
