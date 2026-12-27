### T01#1

- **criterion:** Red first: `tests/test_could_not_run.py` (new) fails on HEAD. Classes include `OutcomeTest`,
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#2

- **criterion:** `OutcomeTest`: a `tests` gate failing with `listen EPERM: operation not permitted 127.0.0.1` gives
- **oracle:** python3 -m unittest -b tests.test_could_not_run.OutcomeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#3

- **criterion:** `NotChargedTest`: after the `could_not_run` attempt, the unit's `attempts` equals its value before
- **oracle:** python3 -m unittest -b tests.test_could_not_run.NotChargedTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#4

- **criterion:** `BriefTest`: the printed halt names the gate and the marker ("could not run: tests, …"), quotes
- **oracle:** python3 -m unittest -b tests.test_could_not_run.BriefTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so do
- **oracle:** python3 -m unittest -b tests.test_could_not_run tests.test_attempt_outcome_contract tests.test_cost_tracking tests.test_human_work_unit
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#1

- **criterion:** Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `CatalogueTest`,
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#2

- **criterion:** `CatalogueTest`: each built-in marker in `GATE-01.md` clause 4 yields `could_not_run` with its
- **oracle:** python3 -m unittest -b tests.test_could_not_run.CatalogueTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#3

- **criterion:** `ProjectMarkerTest`: a declared `{pattern: "pool exhausted: could not reach db", class:
- **oracle:** python3 -m unittest -b tests.test_could_not_run.ProjectMarkerTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#4

- **criterion:** `EvidenceTest`: the `could_not_run` event payload carries `gate`, `command`, `marker` and a
- **oracle:** python3 -m unittest -b tests.test_could_not_run.EvidenceTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so does
- **oracle:** python3 -m unittest -b tests.test_could_not_run tests.test_attempt_outcome_contract
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#1

- **criterion:** Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `BroadRunTest`,
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#2

- **criterion:** `BroadRunTest`: a broad run whose failing gate output matches a marker halts with a
- **oracle:** python3 -m unittest -b tests.test_could_not_run.BroadRunTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#3

- **criterion:** `NoRetryMachineryTest`: with the baseline probe enabled and a unit allowed three attempts, a
- **oracle:** python3 -m unittest -b tests.test_could_not_run.NoRetryMachineryTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#4

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so do the broad-run and baseline
- **oracle:** python3 -m unittest -b tests.test_could_not_run tests.test_gate_broad_run tests.test_rearm_close_broad_run tests.test_baseline_probe tests.test_baseline_escalation_message tests.test_lazy_baseline_e2e tests.test_red_baseline_never_reused
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T04#1

- **criterion:** Red first: `tests/test_could_not_run_docs.py` (new) fails on HEAD; it asserts the methodology doc
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py

### T04#2

- **criterion:** Canonical and packaged copies are identical after the sync script.
- **oracle:** cmp docs/methodology.md specfuse/loop/data/docs/methodology.md
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_could_not_run_docs tests.test_attempt_outcome_contract
- **oracle:** python3 -m unittest -b tests.test_could_not_run_docs tests.test_attempt_outcome_contract tests.test_could_not_run
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `439d3e3687dd6ca86155d9b6c3dc09d36f1fe793`
- **attempt:** `1`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py
