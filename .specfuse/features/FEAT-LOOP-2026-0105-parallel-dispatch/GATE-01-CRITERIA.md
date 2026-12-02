### T01#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` fails on
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T01#2

- **criterion:** `TestConcurrentSessions` asserts from the stub's counter: peak 3 at
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T01#3

- **criterion:** `TestOffMeansUnchanged` asserts clause 1: with the key absent, and separately with a stub
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T02#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestSamePrompt -b` fails on HEAD
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T02#2

- **criterion:** A member whose `prep` halts: no session is started for it, and its outcome is
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestDiffApply -b` fails with the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#2

- **criterion:** Each change kind (added, modified, deleted, renamed, binary, mode-changed, untracked) of the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T03#3

- **criterion:** The conflict case: the main tree's `git status --porcelain` before and after the failed apply
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestEligibility -b` fails with the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#2

- **criterion:** For each rule, the `parallel_batch` event's `excluded` names the unit with that reason, the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T04#3

- **criterion:** A ready set where only one unit is eligible writes no `parallel_batch` event and creates no
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T06#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestNoWorktreeOutlivesRun -b` fails
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T06#2

- **criterion:** The stub-raises case leaves no worktree and the run returns non-zero with the exception
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T07#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestObservable -b` fails with the
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, tests/test_parallel_dispatch_oracle.py

### T07#2

- **criterion:** A serial run's status file content equals today's for the same fixture (assert the bytes).
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, specfuse/loop/progress.py, tests/test_parallel_dispatch_oracle.py

### T05#1

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestHaltFinishesBatch -b` fails
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T05#2

- **criterion:** Case (i)'s `events.jsonl` holds one `human_escalation` (member 1) and a passing
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T05#3

- **criterion:** Case (iii): `git show refs/specfuse/attempts/<WU-ID>/1:src/<unit>.py` succeeds for each
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T09#1

- **criterion:** A new `TestConfigError` class in `tests/test_parallel_dispatch_oracle.py` fails on HEAD and
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T09#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle -b` passes in full.
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_parallel_dispatch_oracle.py

### T08#1

- **criterion:** `diff <(sed -n '/max_parallel_sessions/,/^$/p' .specfuse/verification.yml.example) <(sed -n '/max_parallel_sessions/,/^$/p' specfuse/loop/data/verification.yml.example)`
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, docs/methodology.md, specfuse/loop/data/docs/methodology.md

### T08#2

- **criterion:** `grep -c "max_parallel_sessions" docs/methodology.md specfuse/loop/data/docs/methodology.md`
- **state:** `unverified`
- **covers:** .specfuse/verification.yml.example, specfuse/loop/data/verification.yml.example, docs/methodology.md, specfuse/loop/data/docs/methodology.md

### T10#1

- **criterion:** The proof still catches serial dispatch: with the batched run forced serial
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T10#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T11#1

- **criterion:** With the batched run forced serial (`accepts_cwd=False`), the ratio assertion fails. Show it
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py

### T11#2

- **criterion:** `python3 -m unittest tests.test_parallel_dispatch_oracle.TestConcurrentSessions -b` passes
- **state:** `unverified`
- **covers:** tests/test_parallel_dispatch_oracle.py
