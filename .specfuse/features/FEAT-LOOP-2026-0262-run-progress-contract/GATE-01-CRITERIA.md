### T01#1

- **criterion:** `tests.test_status_contract.TestDocumentedKeys`, `TestIdentity` and `TestReportOnly` fail
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#2

- **criterion:** `TestDocumentedKeys` includes a positive control: monkeypatching an extra key into the
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#3

- **criterion:** Two `loop.run()` calls in the same test produce different `run_id` values; every write of
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#4

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_herdr tests.test_scaffold_data_in_sync -b`
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T01#5

- **criterion:** `python3 -c "from specfuse.loop.progress import write_status, status_path"` exits 0, and
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, scripts/sync-scaffold-docs.txt, tests/test_status_contract.py

### T02#1

- **criterion:** `tests.test_status_contract.TestRunWideHeartbeat` fails on HEAD (remove its skip) and
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#2

- **criterion:** After `run()` returns, and after a run whose stubbed session raises, no thread started by
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#3

- **criterion:** `tests.test_status_contract.TestDocumentedKeys` passes with `activity` documented.
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T02#4

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_herdr -b` passes; no existing
- **state:** `unverified`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_contract.py

### T03#1

- **criterion:** `tests.test_status_contract.TestEventDurations` fails on HEAD (remove its skip) and passes
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py

### T03#2

- **criterion:** Every event in those runs validates through `validate_event` against the packaged schema.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py

### T03#3

- **criterion:** `python3 -m unittest tests.test_run_progress tests.test_gate_timings tests.test_run_gate_result_wiring -b`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_status_contract.py
