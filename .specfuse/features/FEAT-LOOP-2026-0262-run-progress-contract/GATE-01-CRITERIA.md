### T01#1

- **criterion:** `tests.test_status_contract.TestDocumentedKeys`, `TestIdentity` and `TestReportOnly` fail
- **oracle:** python3 -m unittest tests.test_status_contract.TestDocumentedKeys tests.test_status_contract.TestIdentity tests.test_status_contract.TestReportOnly -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#2

- **criterion:** `TestDocumentedKeys` includes a positive control: monkeypatching an extra key into the
- **oracle:** python3 -m unittest tests.test_status_contract.TestDocumentedKeys.test_positive_control_reports_an_added_key -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#3

- **criterion:** Two `loop.run()` calls in the same test produce different `run_id` values; every write of
- **oracle:** python3 -m unittest tests.test_status_contract.TestIdentity.test_one_run_id_per_run tests.test_status_contract.TestIdentity.test_two_runs_differ -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#4

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_herdr tests.test_scaffold_data_in_sync -b`
- **oracle:** python3 -m unittest tests.test_run_progress tests.test_herdr tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#5

- **criterion:** `python3 -c "from specfuse.loop.progress import write_status, status_path"` exits 0, and
- **oracle:** python3 -c "from specfuse.loop.progress import write_status, status_path" && test -f specfuse/loop/data/docs/status-file.md
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T02#1

- **criterion:** `tests.test_status_contract.TestRunWideHeartbeat` fails on HEAD (remove its skip) and
- **oracle:** python3 -m unittest tests.test_status_contract.TestRunWideHeartbeat -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#2

- **criterion:** After `run()` returns, and after a run whose stubbed session raises, no thread started by
- **oracle:** python3 -m unittest tests.test_status_contract.TestRunWideHeartbeat.test_no_thread_after_a_raising_session -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#3

- **criterion:** `tests.test_status_contract.TestDocumentedKeys` passes with `activity` documented.
- **oracle:** python3 -m unittest tests.test_status_contract.TestDocumentedKeys -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#4

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_herdr -b` passes; no existing
- **oracle:** python3 -m unittest tests.test_run_progress tests.test_herdr -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T03#1

- **criterion:** `tests.test_status_contract.TestEventDurations` fails on HEAD (remove its skip) and passes
- **oracle:** python3 -m unittest tests.test_status_contract.TestEventDurations -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py

### T03#2

- **criterion:** Every event in those runs validates through `validate_event` against the packaged schema.
- **oracle:** python3 -m unittest tests.test_status_contract.TestEventDurations.test_first_attempt_pass_and_two_run_unit tests.test_status_contract.TestEventDurations.test_two_run_unit_spans_both_runs tests.test_status_contract.TestEventDurations.test_broad_run_and_judged_durations -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py

### T03#3

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_gate_timings tests.test_run_gate_result_wiring -b`
- **oracle:** python3 -m unittest tests.test_run_progress tests.test_gate_timings tests.test_run_gate_result_wiring -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py
