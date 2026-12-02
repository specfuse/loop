### T01#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` fails on
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestConcurrentSessions): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T01#2

- **criterion:** `TestConcurrentSessions` asserts from the stub's counter: peak 3 at
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestConcurrentSessions): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T01#3

- **criterion:** `TestOffMeansUnchanged` asserts clause 1: with the key absent, and separately with a stub
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestOffMeansUnchanged): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T02#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestSamePrompt -b` fails on HEAD
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestSamePrompt): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T02#2

- **criterion:** A member whose `prep` halts: no session is started for it, and its outcome is
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestSamePrompt (test_member_whose_prep_halts_gets_no_session)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestDiffApply -b` fails with the
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestDiffApply): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#2

- **criterion:** Each change kind (added, modified, deleted, renamed, binary, mode-changed, untracked) of the
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestDiffApply (seven change kinds)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#3

- **criterion:** The conflict case: the main tree's `git status --porcelain` before and after the failed apply
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestDiffApply (conflict cases)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestEligibility -b` fails with the
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestEligibility): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#2

- **criterion:** For each rule, the `parallel_batch` event's `excluded` names the unit with that reason, the
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestEligibility): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#3

- **criterion:** A ready set where only one unit is eligible writes no `parallel_batch` event and creates no
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestEligibility (test_one_eligible_unit_forms_no_batch)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T06#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestNoWorktreeOutlivesRun -b` fails
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestNoWorktreeOutlivesRun): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T06#2

- **criterion:** The stub-raises case leaves no worktree and the run returns non-zero with the exception
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestNoWorktreeOutlivesRun (test_a_raising_session_is_reported_and_leaves_nothing)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T07#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestObservable -b` fails with the
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestObservable): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, tests/test_parallel_dispatch_oracle.py

### T07#2

- **criterion:** A serial run's status file content equals today's for the same fixture (assert the bytes).
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestObservable (test_a_serial_status_file_is_byte_for_byte_unchanged)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, tests/test_parallel_dispatch_oracle.py

### T05#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestHaltFinishesBatch -b` fails
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestHaltFinishesBatch): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T05#2

- **criterion:** Case (i)'s `events.jsonl` holds one `human_escalation` (member 1) and a passing
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestHaltFinishesBatch): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T05#3

- **criterion:** Case (iii): `git show refs/specfuse/attempts/<WU-ID>/1:src/<unit>.py` succeeds for each
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestHaltFinishesBatch (test_an_interrupt_keeps_every_members_work)): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T09#1

- **criterion:** A new `TestConfigError` class in `tests/test_parallel_dispatch_oracle.py` fails on HEAD and
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (TestConfigError): exit 0, Ran 41, OK; same module on the pre-feature pinned driver (tree 2516eb89): exit 1, the class fails
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T09#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle -b` passes in full.
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle -v -b (the whole oracle module): exit 0, Ran 41, OK
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T08#1

- **criterion:** `diff <(sed -n '/max_parallel_sessions/,/^$/p' .specfuse/verification.yml.example) <(sed -n '/max_parallel_sessions/,/^$/p' specfuse/loop/data/verification.yml.example)`
- **oracle:** sed range of max_parallel_sessions block from both verification.yml.example copies into files, cmp exit 0 (117 lines); cmp of the whole files exit 0
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, docs/methodology.md, specfuse/loop/data/docs/methodology.md

### T08#2

- **criterion:** `grep -c "max_parallel_sessions" docs/methodology.md specfuse/loop/data/docs/methodology.md`
- **oracle:** grep -c max_parallel_sessions: 2 and 2; cmp of both methodology.md exit 0; grep finds parallel_batch_finished and parallel_apply_conflict
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, docs/methodology.md, specfuse/loop/data/docs/methodology.md

### T10#1

- **criterion:** The proof still catches serial dispatch: with the batched run forced serial
- **oracle:** probe with accepts_cwd=False at max_parallel_sessions 3: serial 16.786 s, forced-serial 16.701 s, ratio 0.995 (limit 0.75), peak 1
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T10#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b five times in a row: 5 of 5 exit 0, each Ran 2 tests OK in 29.5, 27.4, 27.0, 27.4, 26.9 s
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T11#1

- **criterion:** With the batched run forced serial (`accepts_cwd=False`), the ratio assertion fails. Show it
- **oracle:** probe with accepts_cwd=False at max_parallel_sessions 3: serial 16.786 s, forced-serial 16.701 s, ratio 0.995 (limit 0.75), peak 1
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T11#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
- **oracle:** python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b five times in a row: 5 of 5 exit 0, each Ran 2 tests OK in 29.5, 27.4, 27.0, 27.4, 26.9 s
- **kind:** `narrow`
- **state:** `pass`
- **attempt:** `1`
- **covers:** tests/test_parallel_dispatch_oracle.py
