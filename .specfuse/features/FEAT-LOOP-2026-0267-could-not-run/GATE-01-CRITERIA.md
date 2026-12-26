### T01#1

- **criterion:** Red first: `tests/test_could_not_run.py` (new) fails on HEAD. Classes include `OutcomeTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#2

- **criterion:** `OutcomeTest`: a `tests` gate failing with `listen EPERM: operation not permitted 127.0.0.1` gives
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#3

- **criterion:** `NotChargedTest`: after the `could_not_run` attempt, the unit's `attempts` equals its value before
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#4

- **criterion:** `BriefTest`: the printed halt names the gate and the marker ("could not run: tests, …"), quotes
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so do
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#1

- **criterion:** Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `CatalogueTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#2

- **criterion:** `CatalogueTest`: each built-in marker in `GATE-01.md` clause 4 yields `could_not_run` with its
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#3

- **criterion:** `ProjectMarkerTest`: a declared `{pattern: "pool exhausted: could not reach db", class:
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#4

- **criterion:** `EvidenceTest`: the `could_not_run` event payload carries `gate`, `command`, `marker` and a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so does
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#1

- **criterion:** Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `BroadRunTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#2

- **criterion:** `BroadRunTest`: a broad run whose failing gate output matches a marker halts with a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#3

- **criterion:** `NoRetryMachineryTest`: with the baseline probe enabled and a unit allowed three attempts, a
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T03#4

- **criterion:** `python3 -m unittest tests.test_could_not_run -b` passes, and so do the broad-run and baseline
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_could_not_run.py

### T04#1

- **criterion:** Red first: `tests/test_could_not_run_docs.py` (new) fails on HEAD; it asserts the methodology doc
- **state:** `unverified`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py

### T04#2

- **criterion:** Canonical and packaged copies are identical after the sync script.
- **state:** `unverified`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py

### T04#3

- **criterion:** `python3 -m unittest tests.test_could_not_run_docs tests.test_attempt_outcome_contract
- **state:** `unverified`
- **covers:** docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_could_not_run_docs.py
