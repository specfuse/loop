# Retrospective — FEAT-LOOP-2026-0105, parallel dispatch of the ready frontier

## Gate 1

## Verdict

`met` (advisory). The gate's `feature_oracle` passes fresh (41 tests, 0 skipped). Against the
pre-feature driver the same module fails in every class except the clause-1 "off" class, which is
the intended result. No `unittest.skip` survives, no oracle run left a worktree, and the serial
event sequence equals the key-absent run's. Wall-clock saving with real `claude -p` sessions is not
evidenced here (see "What the loop did NOT verify").

## Measurements

"Fresh" means run in this close. No git command was typed: the one changed pre-existing test and
the changed-file list below come from file modification times against `PLAN.baseline.json`, not
from a diff. Scripts and logs lived under `$TMPDIR`; `HOME` pointed under `$TMPDIR` for every
test run, because the sandbox denies the driver's `~/.claude/session-env`. This close edited no
file under `specfuse/`, `scripts/` or `tests/`.

carried forward: 0 criteria, re-measured: 26

### feature_oracle: PASS

Fresh. `python3 -m unittest tests.test_parallel_dispatch_oracle -v -b`: exit 0, `Ran 41 tests in
123.359s`, `OK`, 41 lines ending `ok`, none `skipped`. `grep -c "unittest.skip"
tests/test_parallel_dispatch_oracle.py`: `0`. `git worktree list` after the run: the main tree and
one unrelated worktree (`loop-roadmap-wt`, not this feature's); `.git/specfuse-sessions` does not
exist.

### Control: the oracle against the pre-feature driver

Fresh. A temporary copy carried the current `specfuse/` and `tests/` with `specfuse/loop`
replaced by the pinned pre-feature build (tree `2516eb89…`, `grep -c "max_parallel_sessions\|parallel_batch"
loop.py` is 0). Printed module paths confirmed both imports resolved to the copy.
`python3 -m unittest tests.test_parallel_dispatch_oracle -b` there: exit 1, `Ran 41 tests in
164.974s`, `FAILED (failures=26, errors=15)` (subtests count separately). Classes with a failure:
`TestConcurrentSessions` (the three-unit test), `TestSamePrompt` (the batched-prompt test),
`TestDiffApply`, `TestEligibility`, `TestSelectParallelBatch`, `TestHaltFinishesBatch`,
`TestNoWorktreeOutlivesRun`, `TestObservable`, `TestConfigError`. No failure in
`TestOffMeansUnchanged`, the serial control `test_the_same_gate_at_one_runs_one_session_at_a_time`,
or `test_member_whose_prep_halts_gets_no_session`: with the setting off the old driver is already
serial, which is what clause 1 asserts.

### Measured `wall_seconds` against `sum_session_seconds`

Fresh. The oracle's own tests assert these but do not print them. A probe
(`$TMPDIR/probe_wall.py`) subclassed the oracle's `_RunCase`, ran the same fixture
(`_run_gate`, three independent units, stub sessions) serially and at `max_parallel_sessions: 3`,
and printed the run's `parallel_batch_finished` payload. One run each:

| Stub session | Serial `loop.run()` wall | Batched `loop.run()` wall | Ratio | Peak sessions (serial / batched) | `wall_seconds` | `sum_session_seconds` |
|---|---|---|---|---|---|---|
| 5.0 s (`TestConcurrentSessions` fixture) | 16.139 s | 7.121 s | 0.441 | 1 / 3 | 6.262 | 15.110 |
| 2.0 s (`TestObservable` fixture) | 7.096 s | 3.282 s | 0.462 | 1 / 3 | 2.829 | 6.063 |

The batch's `wall_seconds` is 41% and 47% of its `sum_session_seconds`, each batch about one
session length plus 0.8 to 1.3 s of batch overhead. The `loop.run()` wall includes start-up and the
serial judge and squash path, which both runs pay. Both batched runs ended with `git worktree list`
showing one entry and `git branch` showing only `main` and the feature branch.

Stability: `TestConcurrentSessions` five times in a row (`Ran 2 tests`, `OK`, exit 0 each time): 29.529 s, 27.418 s, 26.960 s, 27.411 s, 26.940 s. The runs print no wall times, so the five pairs asked for by T10#2 and T11#2 are not reported; only that the assertions held five times.

The ratio assertion catches serial dispatch: the same fixture at `max_parallel_sessions: 3` with a
`dispatch` that takes no `cwd` (`accepts_cwd=False`) measured serial wall 16.786 s, forced-serial
wall 16.701 s, ratio 0.995, peak 1; the test requires a ratio under 0.75 and a peak of 3, so it
fails (T10#1, T11#1). This was a probe, not an edit to the test.

### `parallel_batch` events in this feature's own `events.jsonl`

Counted by `event_type` over `events.jsonl` (655 lines): `parallel_batch` 0 and
`parallel_batch_finished` 0. `grep -c parallel_batch` finds 2 lines, 529 and 530, a
`terminal_judge_editing_evaluated` and a `human_escalation` record whose `reason`, `hits` and
`message` text mention the string; neither is a batch event. This repository leaves
`defaults.max_parallel_sessions` unset and every unit edited `specfuse/loop/loop.py`, so decision
5(c) kept every unit serial, as expected. This is the baseline the post-merge checklist compares
against.

### Per-criterion re-verification (26 entries, `GATE-01-CRITERIA.md`)

| Entries | Check | Result |
|---|---|---|
| T01#1, T02#1, T03#1, T04#1, T05#1, T06#1, T07#1, T09#1 ("fails on HEAD, passes after") | the oracle run above (passes) and the control run (class fails on the pre-feature driver) | pass. The "with the skip removed" half is read as the control: this close cannot remove a skip, none exists |
| T01#2, T01#3, T02#2, T03#2, T03#3, T04#2, T04#3, T05#2, T05#3, T06#2, T07#2, T09#2 | the named test in the oracle run | pass |
| T08#1 | `sed -n '/max_parallel_sessions/,/^$/p'` of both examples into files, `cmp`: exit 0, 117 lines, non-empty. `cmp` of the whole two example files: exit 0 | pass |
| T08#2 | `grep -c "max_parallel_sessions"`: 2 in `docs/methodology.md`, 2 in the shipped copy; `cmp` of the two methodology files: exit 0; `grep -n "parallel_batch_finished\|parallel_apply_conflict"` finds both, lines 477, 521, 751, 761 in each | pass |
| T10#1, T11#1 | forced-serial probe above | pass |
| T10#2, T11#2 | `TestConcurrentSessions` five times: see Stability above | pass (five of five) |

The unit-time "show it in the RESULT notes" halves were the units' own and are not re-run beyond
the probe and runs above.

## Definition of done, clause by clause

All proven by the oracle run above, each with `loop.run()` in a temporary git repository, only
`dispatch` and `verify` stubbed, and `max_parallel_sessions` written to the repository's
`.specfuse/verification.yml`.

| Clause | Proven by | What it asserts |
|---|---|---|
| 1. Off means unchanged | `TestOffMeansUnchanged` (3 tests) | key absent, and a `dispatch` with no `cwd=`: one `git worktree list` entry throughout, no `parallel_batch*` event, the same event sequence in every off case. The control run shows these pass on the old driver |
| 2. Concurrent sessions | `TestConcurrentSessions` (2 tests) | stub-counted peak 3 at `3` and peak 1 at `1`; batched wall under 0.75 times a serial run of the same fixture; three `done`; squashes in plan order each holding only its unit's files |
| 3. Same prompt | `TestSamePrompt` (2 tests) | batched session prompt and pre-created files equal the serial path's; a member whose `prep` halts gets no session |
| 4. Diffs onto a moved `HEAD` | `TestDiffApply` (9 tests) | added, modified, deleted, renamed, binary, mode-changed, untracked; a failed apply leaves `git status --porcelain` unchanged, writes `parallel_apply_conflict` with cost, and re-runs the unit serially once without consuming an attempt |
| 5. Strict eligibility | `TestEligibility` (5 tests) and `TestSelectParallelBatch` (5 tests) | each exclusion (type, shared `produces:`, driver surface, budget) with its paired control; one eligible unit forms no batch |
| 6. A halt finishes the batch first | `TestHaltFinishesBatch` (6 tests) | a blocked member, a driver-restart halt and a pre-existing-failure halt wait for the batch; the budget brake stops the next batch not the running one; an interrupt keeps each member's work under `refs/specfuse/attempts/`; a real session process is killed |
| 7. No worktree outlives a run | `TestNoWorktreeOutlivesRun` (5 tests, one with 5 subtests) | worktrees under the git common dir, none left after each class's run, a raising session reported and cleaned, a stale worktree removed at start-up and named, other worktrees and live runs left alone |
| 8. Observable | `TestObservable` (2 tests) | every running session named in the status file while the batch runs and absent after; `parallel_batch_finished` carries members, outcomes, `wall_seconds`, `sum_session_seconds`; a serial run's status file is byte-for-byte the same |
| 9. Documented | `TestConfigError` (2 tests), plus T08#1 and T08#2 above | `0`, `-1`, `"3"`, `True`, `2.5` stop the run with `CONFIGURATION ERROR` naming `.specfuse/verification.yml` and the key before any dispatch; both example copies and both methodology copies describe the setting |
| 10. Nothing else changes | the gate's broad run, and the list below | see below |

`grep -c "unittest.skip" tests/test_parallel_dispatch_oracle.py`: `0`. Fresh.

## Pre-existing tests changed

One file, found by modification time (no git): `tests/test_guard_refusal_failure_class.py`. It gained
`"parallel_apply_conflict"` in `NON_GUARD_OUTCOMES`, with a three-line comment. Why: that test
requires every outcome the driver emits to be either a guard refusal or a named non-guard outcome,
and T03 added an outcome no `assert_*` guard produces. It is forced by new report text, no
assertion is removed, and the new entry widens the exempt set by exactly the one outcome. The
reading that it does not weaken the test is this close's; the judge may differ. No other file under
`tests/`, `scripts/` or `docs/` outside the feature's own deliverables is newer than the baseline
file.

Source files changed besides tests, by the same method: `specfuse/loop/loop.py`,
`specfuse/loop/progress.py`, `specfuse/loop/data/schemas/driver-event.schema.json`,
`.specfuse/verification.yml.example` and its shipped copy, `docs/methodology.md` and its shipped
copy.

## What happened

Eleven units: nine substantive (T01 to T09) and two oracle-hardening units (T10, T11) added after
the T04 and T08 attempts found the clause-2 wall assertion flaky under load. T08 blocked once
(attempt 1, 35 s) because the shipped code had no CONFIGURATION ERROR for an invalid
`max_parallel_sessions`, which `PLAN.md` decision 3 and clause 9 require; T09 was added, then T08
re-armed and passed. The terminal judge-editing stop fired at the first close dispatch (`loop.py`
and the examples are judge surfaces) and was acknowledged by the operator with a reason.

## Cost analysis

Reconciled against `attempt_outcome` events in this feature's `events.jsonl` (14 outcomes). The
unit frontmatter `cost_usd` agrees except T08, whose frontmatter holds only its passing attempt.

| Unit | Planned USD | Attempts | Actual USD | Actual / planned | Agent minutes |
|---|---|---|---|---|---|
| T01 | 4.50 | 1 | 1.109 | 25% | 11.2 |
| T02 | 3.50 | 1 | 0.651 | 19% | 18.3 |
| T03 | 4.00 | 2 | 2.041 | 51% | 32.5 |
| T04 | 3.50 | 2 | 1.303 | 37% | 25.8 |
| T05 | 4.50 | 1 | 1.320 | 29% | 17.6 |
| T06 | 3.50 | 1 | 0.692 | 20% | 14.1 |
| T07 | 3.00 | 1 | 0.737 | 25% | 13.2 |
| T08 | 1.50 | 2 (one blocked) | 0.997 | 66% | 28.9 |
| T09 | 1.50 | 1 | 0.444 | 30% | 13.1 |
| T10 | 1.00 | 1 | 0.276 | 28% | 5.2 |
| T11 | 1.00 | 1 | 0.289 | 29% | 37.6 |
| Units total | 31.50 | 14 | 9.860 | 31% | 217.6 |
| G1-CLOSE | 8.00 | this attempt | not yet recorded | n/a | n/a |

The gate's `cost_budget_usd` is 36.00. The units' planned costs sum to 31.50 and the close's 8.00
brings the plan to 39.50, 3.50 over the budget; the two oracle-hardening units (2.00 planned) were
added after the 36.00 figure was set. Actuals are far under plan on every unit; the planned figures
look sized for a model run that cost about 3 times more than these Sonnet sessions did. The close's
own cost is written by the driver after this attempt and is not in the table. T11 shows the widest
gap between cost and time (0.289 USD, 37.6 agent minutes), the unit that ran five load-sensitive
test runs in-session.

### Failure-class breakdown

| Unit, attempt | Outcome | Class | Cause |
|---|---|---|---|
| T03, 1 | failed | `tests` | `test_modified`: `b'one\ncaf\xe9\n' != b'one\r\ncaf\xe9\r\n'`, the bytes differed in line endings (`\n` against `\r\n`); fixed in attempt 2 |
| T04, 1 | failed | `tests` | `test_three_units_run_at_once_and_land_one_at_a_time`: wall `4.5462252` against the 4.5 s limit, a timing flake of the clause-2 proof, not a code defect; led to T10 and T11 |
| T08, 1 | blocked | agent-reported | plan-level contradiction: the shipped code lacked the CONFIGURATION ERROR clause 9 requires; led to T09 |

## Consumer-visible contract changes

Written with `python3 -m specfuse.loop.changelog_fragments add`, each tracing to
`FEAT-LOOP-2026-0105`; `python3 -m specfuse.loop.changelog_fragments check` exits 0.

1. `defaults.max_parallel_sessions` in `.specfuse/verification.yml` (added; default 1, off), distinct
   from `defaults.max_parallel`. A value that is not an integer of at least 1 is a CONFIGURATION
   ERROR naming the file and the key.
2. The `parallel_batch` event (added), registered in `driver-event.schema.json`.
3. The `parallel_batch_finished` event (added), registered in the same schema.
4. The `parallel_apply_conflict` `attempt_outcome` value (added).
5. The start-up sweep of stale session worktrees under `specfuse-sessions/` in the git common dir,
   and the `refs/specfuse/attempts/<WU-ID>/<N>` saves an interrupted batch makes (added).

No removal or rename. The human acknowledgement of this list is the reviewer's.

## What the loop did NOT verify

Every item is outside what a stubbed `claude -p` can show. Each points at `PLAN.md`'s post-merge
checklist unless stated.

- **Wall-clock saving with real `claude -p` sessions on a real feature.** The oracle's sessions are
  stubs that sleep. The ratios above prove concurrency and bounded overhead, not the saving a real
  gate sees. Post-merge checklist, second item: run a feature with two or more independent units at
  `max_parallel_sessions: 3` in the generator or an application repository and report each
  `parallel_batch_finished` event's `wall_seconds` against `sum_session_seconds`. This repository
  cannot show it: decision 5(c) keeps its own units serial.
- **API rate-limit behaviour with several sessions at once.** No test sends a request. Whether
  three concurrent sessions hit a provider's limits, and how the driver's retry and zero-token-skip
  paths behave under them, is unmeasured. Same post-merge run; no follow-up filed.
- **Machine load when sessions run their own test suites at once.** Stubs only write one file and
  sleep. Real sessions run narrow test tiers in their worktrees concurrently, and the load can
  change the clause-2 ratio and flake other timing tests. The same post-merge run should note
  `wall_seconds` against a serial run of the same gate; no follow-up filed.
- **A real Ctrl-C mid-batch.** `test_an_interrupt_keeps_every_members_work` raises
  `KeyboardInterrupt` inside a stub and `test_stopping_a_real_session_kills_its_process` kills a
  real child process, but no human signal reached a running driver. Post-merge checklist, third
  item: after one killed run confirm `git worktree list` shows only the main tree once the next run
  starts, and that each session's work is under `refs/specfuse/attempts/`.
- **This repository's own setting.** `defaults.max_parallel_sessions` stays unset here, so the
  driver's own dogfood runs are serial. Post-merge checklist, first item.
- **Windows.** The worktree sweep, process-group kill and path handling were run on macOS only.
- **Re-arm and `produces:`-shape refusals.** A batched session whose unit is refused at re-arm or
  produces-shape discards the session without recording its cost (T05's note). Not changed or
  tested here.
- **Where this close could not measure.** The "fails on HEAD with the skip removed" halves of the
  units' criteria were read as the control run above; the skipped-stub state of each earlier commit
  was not reconstructed.

## Notes for the human reviewer

- The roadmap's detail section for this feature (`.specfuse/roadmap.md`, anchor
  `feat-loop-2026-0105`) still describes per-unit claims and a shared-verification dedup that this
  feature deliberately did not build (judging stays serial, one `.loop.lock`). This close did not
  edit it; the terminal flip changes only the status. Whether to reword it is your call.
- The clause-10 reading about `tests/test_guard_refusal_failure_class.py` is the one judgement in
  the pre-existing-test list.

## Lessons

Staged to `LEARNINGS-pending.md` (`autonomy_default: auto` forbids appending to
`.specfuse/LEARNINGS.md` from the close): three entries, on serial-control wall assertions, on a new
`attempt_outcome` value needing the registry test and both methodology copies, and on a feature
that edits the dispatcher being unable to dogfood itself.
