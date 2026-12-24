# Retrospective — FEAT-LOOP-2026-0262

## Gate 1

Intermediate close of gate 1 (contract and liveness: handoff items 1, 2, 5). Three
loop-dispatched implementation units (T01–T03). This session re-ran every oracle fresh,
annotated `GATE-01-CRITERIA.md`, answered the report-only question, wrote the changelog
fragments, promoted the gate's lessons and wrote this section.

### Measurements

Every command below was run in this session from the repository root with the checkout's
`.venv` active, exit codes read directly. HEAD was `de8c8b9ba52a77287dbe52cf33e04f4532ec0301`
plus this close's own uncommitted edits (this file, `GATE-01-CRITERIA.md`,
`.specfuse/LEARNINGS.md`, three `changelog.d/` fragments). None of those touch a path in any
criterion's `covers:`. The test commands ran outside the sandbox: `loop.run()` writes under the
user's Claude config directory, which the sandbox refuses.

### feature_oracle: PASS

Command: `python3 -m unittest tests.test_status_contract -v -b` (exit 0): `Ran 21 tests` /
`OK`, no `skipped=` marker. `grep -c "unittest.skip" tests/test_status_contract.py` prints `0`:
T01 created the module with the clause 3 and 4 classes skipped by owner, and T02 and T03 each
removed their own. No skip survives to the close.

| class | DoD clause | tests |
| --- | --- | --- |
| `TestDocumentedKeys` | 1 | 5 |
| `TestIdentity` | 2 | 4 |
| `TestReportOnly` | 5 | 2 |
| `TestRunWideHeartbeat` | 3 | 6 |
| `TestEventDurations` | 4 | 4 |

### Per-criterion oracles (12 criteria, `GATE-01-CRITERIA.md`)

carried forward: 0 criteria, re-measured: 12

All twelve were `unverified` on entry. Each now records its oracle command, `kind: narrow`,
`state: pass`, `attempt: 1` and `proved_at_sha` `de8c8b9b…`.

| criterion | oracle | ran |
| --- | --- | --- |
| T01#1 | `TestDocumentedKeys TestIdentity TestReportOnly` | 11 tests, OK |
| T01#2 | `TestDocumentedKeys.test_positive_control_reports_an_added_key` | 1 test, OK |
| T01#3 | `TestIdentity.test_one_run_id_per_run`, `test_two_runs_differ` | 2 tests, OK |
| T01#4 | `tests.test_run_progress tests.test_herdr tests.test_scaffold_data_in_sync` | 65 tests, OK |
| T01#5 | `python3 -c "from specfuse.loop.progress import write_status, status_path" && test -f specfuse/loop/data/docs/status-file.md` | exit 0 |
| T02#1 | `TestRunWideHeartbeat` | 6 tests, OK |
| T02#2 | `TestRunWideHeartbeat.test_no_thread_after_a_raising_session` | 1 test, OK |
| T02#3 | `TestDocumentedKeys` | 5 tests, OK |
| T02#4 | `tests.test_run_progress tests.test_herdr` | 61 tests, OK |
| T03#1 | `TestEventDurations` | 4 tests, OK |
| T03#2 | the three run-driving `TestEventDurations` tests (each validates every event through `validate_event` against the packaged schemas) | 3 tests, OK |
| T03#3 | `tests.test_run_progress tests.test_gate_timings tests.test_run_gate_result_wiring` | 55 tests, OK |

Also run: the four pre-existing test modules this gate edited,
`tests.test_parallel_dispatch_oracle.TestObservable tests.test_scaffold_init tests.test_scaffold_resources`
(20 tests, OK); `tests.test_init_integration` ran in the driver's clean broad run.
`cmp docs/status-file.md specfuse/loop/data/docs/status-file.md` exits 0, and
`scripts/sync-scaffold-docs.txt` line 20 lists `docs/status-file.md`.

### Broad run (the driver's, not re-run here)

`events.jsonl` has three `broad_run_result` events for gate 1:

1. 18:25:05, `ok: false`: `tests` hit its 1800 s ceiling (`duration_seconds: 1800.077`) with
   no failing test while the machine's load average ran 12–21 (commit `a8f67964`); `coverage`
   rode along as `no_gate_marker`. This run was on a driver build pinned before T03, so the
   event has no `duration_seconds`.
2. 19:55:53, `ok: false`: `tests` `(failures=4,`. Three scaffold tree lists did not expect the
   newly packaged `docs/status-file.md`, and the serial status-file oracle in
   `tests/test_parallel_dispatch_oracle.py` compared bytes without the new keys. Fixed in
   `1a2ab543`. This event carries `duration_seconds: 1072.729`.
3. 20:31:40, `ok: true`, `failing: []`, on the tree in `GATE-01.md`'s `broad_run:` block,
   `duration_seconds: 1828.217`. `tests` took 1729.5 s of that.

### Live observation on this run

The driver running this close started at 20:01:12 on a build that includes T01–T03. Its
`work/STATUS.json`, read during this session, carried `schema_version: 1`, `pid`, `host`,
`heartbeat_seconds: 30`, the feature `branch`, `repo_root`, a `run_id` of the form
`FEAT-LOOP-2026-0262@20261224T200112134877Z-<pid>`, `phase: agent`, `activity: close`, and
an `updated_at` 22 s old (under one heartbeat). Events 2 and 3 above are live
`duration_seconds` on `broad_run_result`. No `task_completed` in this feature carries
`wall_seconds` yet: T01–T03 completed on older pinned builds.

### Definition of done, clause by clause

| clause | proven by | result |
| --- | --- | --- |
| 1. Documented: doc lists every written key; collected from real writes; positive control; packaged copy; listed in the sync list | `TestDocumentedKeys` (keys collected by spying `write_status` during a real `loop.run()`, the stop write included; `test_positive_control_reports_an_added_key`); `test_packaged_copy_exists`; `cmp` and `grep` above | proven. Gap: the "doc lists a key never written" direction is not asserted, and the collecting run reaches no batch wait, so `batch_sessions` is never seen in it. See "What the loop did NOT verify" 3 |
| 2. Versioned, with identity, on every write incl. the stop write; `run_id` format, fixed per run, different per run | `TestIdentity` (four tests, including the stop write before `begin_run`); live STATUS.json above | proven, **with one deviation**: `run_id`'s timestamp is `YYYYMMDDTHHMMSS` + microseconds + `Z` (`%Y%m%dT%H%M%S%fZ`), not `YYYYMMDDTHHMMSSZ` as clause 2 and PLAN decision 5 write it. See "Findings for G1-PLAN" 1 |
| 3. Heartbeat for the whole run: `updated_at` advances ≥ 2 times in 3 s under each of broad run, judge, batch wait with the matching `activity`; `attempt` / `close` / `between`; `phase` unchanged; no thread left after return or raise | `TestRunWideHeartbeat`: three `_beats_under` tests sample STATUS.json live for 3 s under `set_run_activity(...)`; `test_call_sites_are_wrapped` (AST: `gate_broad_run_check`, the judge `run`, and `session_batch.wait` sit inside the matching `with`); `test_no_thread_after_a_raising_session`; `test_attempt_and_close_activity_values`; the serial-run byte oracle in `test_parallel_dispatch_oracle` keeps every `phase` value | proven at the helper and the wiring, **not through `loop.run()`** as the clause says. `close` observed live (above), not in a test. See "did NOT verify" 1 and 2 |
| 4. `wall_seconds` on `task_completed` from the first `task_started` at the current `re_arm_count`, retries across two runs included; `duration_seconds` on `broad_run_result` and `judged`; all validate | `TestEventDurations`: `test_two_run_unit_spans_both_runs` (first run fails twice, second passes, `wall_seconds ≥` the sleep between runs: the positive control), `test_broad_run_and_judged_durations` (stub sleeps, values within `[0.9 × sleep, sleep + 5)`), `test_helper_never_raises`; every event validated against the packaged schemas | proven. Gap: no test has a `task_started` at an older `re_arm_count` to show it is excluded. See "did NOT verify" 4 |
| 5. Report only: no verdict module reads STATUS.json or `progress.py`; existing keys and fields keep name and meaning; existing tests pass unchanged except forced edits, each named | `TestReportOnly` (AST import scan + `STATUS.json` string scan over eleven verdict modules, with a positive control); the diff review below; the clean broad run | proven; the four edited tests are named below. The three scaffold tree edits are forced by clause 1's packaging, not by "new fields in a text-matching assertion" (the clause's only stated exemption) |

### Did any existing STATUS.json key or event payload field change name or meaning?

**No.** This is the answer the hub's reader waits on, so here is how it was reached: by reading
the full gate diff of `specfuse/loop/progress.py` and `specfuse/loop/loop.py` against `main`,
not by trusting the units' reports.

STATUS.json, key by key:

- `feature`, `wu_id`, `attempt`, `max_attempts`, `gate`, `gates_running`, `started_at`,
  `stop_reason`, `batch_sessions`: no line that sets them changed.
- `phase`: no call that sets it changed; `activity` was added beside it (PLAN decision 6). The
  serial-run oracle still byte-matches every `phase` value of a run.
- `updated_at`, `elapsed_seconds`: same meaning (time of this write; seconds since
  `started_at`). They are now rewritten during broad runs, judges, closes and batch waits as
  well, which is the point of the gate. A reader that took a quiet `updated_at` to mean "not in
  an attempt" will now see it move; that was never its documented meaning.
- `files_touched`: still refreshed only while an attempt runs; after the attempt the beat
  keeps the last list, as before.
- New keys only: `schema_version`, `pid`, `host`, `heartbeat_seconds`, `branch`, `repo_root`,
  `run_id`, `activity`. They are serialized **before** `feature`, so a reader that matched the
  file's bytes or assumed `feature` comes first breaks; a JSON reader does not. The doc's first
  rule says to ignore unknown keys.

Event payloads: `task_completed` gains `wall_seconds`; `broad_run_result` and `judged` gain
`duration_seconds` (the `judged` dict is copied with the key added after
`record_judge_cost_fold` reads it, so the cost fold sees what it saw before). No field was
removed or renamed and no other payload was touched.

Existing tests edited (clause 5 asks each to be named):

- `tests/test_parallel_dispatch_oracle.py` `TestObservable`: the serial status-file oracle now
  asserts each contract key is present, removes the eight new keys, then byte-compares the rest
  exactly as before. No assertion was removed; key order of the old fields is still checked.
- `tests/test_scaffold_init.py`, `tests/test_scaffold_resources.py`,
  `tests/test_init_integration.py`: each adds `docs/status-file.md` to its expected scaffold
  tree. One added expected entry each; nothing removed.
- `tests/test_run_progress.py` and `tests/test_herdr.py` are unedited.

So the escalation trigger does not fire, and gate 2 may build on these fields.

### Consumer-visible contract changes

Enumerated across T01–T03, for acknowledgment. Each is a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0262`, written with `python3 -m specfuse.loop.changelog_fragments add`
(this repository's `changelog.mode` is `fragments`; they collate into `CHANGELOG.md`'s
Unreleased section at release).

- **Added: `docs/status-file.md`, packaged under `specfuse/loop/data/docs/`.** It documents
  every STATUS.json key, with its type, meaning, and when it is written, plus the reader rules.
- **Added: `schema_version` (currently `1`) and the identity keys** `pid`, `host`,
  `heartbeat_seconds`, `branch`, `repo_root`, `run_id`, on every write including the stop write.
  `run_id` is opaque. A stop write for a run that never started carries `null` for the run's
  own values.
- **Added: the run-wide heartbeat and `activity`.** `updated_at` refreshes every
  `heartbeat_seconds` from run start to stop, through broad runs, judges, closes and batch
  waits. `activity` is `attempt | broad_run | judge | close | batch_wait | between`. The
  documented dead-driver rule: `updated_at` older than 3 × `heartbeat_seconds`, `pid` gone on
  `host`, and `phase` not `stopped`.
- **Added: event durations.** `wall_seconds` on `task_completed`; `duration_seconds` on
  `broad_run_result` and `judged`.

No removals or renames. One ordering note for byte-matching readers: the new keys come first.

### Findings for G1-PLAN

1. **`run_id` deviates from the format the plan fixed.** The code writes
   `<feature_id>@<YYYYMMDDTHHMMSS><microseconds>Z-<pid>`. The plan's `YYYYMMDDTHHMMSSZ` cannot
   guarantee "different for two runs" when two runs start in the same second in one process
   (the oracle's own setup), which is likely why T01 added microseconds; T01 did not block or
   say so. No reader is affected (the doc says opaque, compare for equality only, and gate 2
   and gate 3 do not parse it), and this is a new key, so it is outside the escalation trigger.
   Recommendation: amend PLAN decision 5's text to "opaque; currently
   `<feature_id>@<UTC start with microseconds>-<pid>`" rather than change the code. This needs
   the operator's acknowledgment at review.
2. **The broad `tests` gate is close to its ceiling.** It took 1800 s (timeout, under load),
   1008.6 s, and 1729.5 s in gate 1's three runs; `a8f67964` measured the same suite prefix at
   266 s on this branch against 220 s on `main` at normal load. Whether the branch itself makes
   the suite slower (every `loop.run()` test now starts and joins a heartbeat thread) or the
   machine was loaded was not established. Gate 2 adds more run-driving tests. Re-measure on a
   quiet machine before gate 2's broad run, or raise the timeout.
3. **Clause 3 was proved at the helper, not through `run()`**, while
   `JudgeClosePathCase` (used by T03) reaches a broad run and a judge inside `run()`. Gate 2's
   oracle should name the fixture that reaches each phase it asserts on.

### What the loop did NOT verify

1. **Live beats through `loop.run()` during a broad run, a judge and a batch wait.** Reason:
   T02's fixture reaches none of them, so the tests sample under `set_run_activity()` directly
   and an AST check proves the three call sites are wrapped. Where it gets checked: the PLAN's
   post-merge checklist, third item (a real broad run of several minutes with `activity:
   broad_run` and a moving `updated_at`); gate 2's oracle can sample inside
   `JudgeClosePathCase` (Finding 3).
2. **`activity: close` in a test.** Reason: the fixture feature reaches no close, so
   `test_attempt_and_close_activity_values` asserts only `values ⊆ {attempt, close}`. Where it
   gets checked: observed live in this session (the running close's STATUS.json reads `close`).
3. **The doc's reverse direction and `batch_sessions`.** Reason: `TestDocumentedKeys` asserts
   no written key is undocumented, but not that every documented key is written, and its run
   has no batch wait, so `batch_sessions` (and `stop_reason` as a non-null value) is
   documented without being seen written in that test. Where it gets checked: existing batch
   tests in `tests/test_parallel_dispatch_oracle.py` write `batch_sessions`; the reverse check
   itself is unowned, and G1-PLAN may add it to gate 2's oracle.
4. **`re_arm_count` filtering in `unit_wall_seconds`.** Reason: no test has a `task_started`
   at an older `re_arm_count`. Where it gets checked: code review of the gate diff (the filter
   is one comparison); the first real re-armed unit after merge.
5. **The dead-driver rule.** Reason: it is a documented reader rule; no test kills a driver and
   applies it. Where it gets checked: the hub's reader, which switches its liveness check to
   `updated_at` + `heartbeat_seconds` + `pid` after merge (PLAN post-merge checklist, first item).
6. **`branch: null` when detached.** Reason: no test runs on a detached HEAD;
   `run_identity()` maps git's empty answer to `None`. Where it gets checked: code review only.
7. **The "fails on HEAD" halves** of T01#1, T02#1 and T03#1. Reason: re-observing them needs
   the pre-change tree, and a close may not run git. Each unit claimed them in its own attempt
   (T03 says it did not run its tests on HEAD). Where it gets checked: nowhere further; the
   passing half was re-run here.
8. **`wall_seconds` on a real `task_completed`.** Reason: all three units completed on driver
   builds pinned before T03. Where it gets checked: G1-PLAN's own `task_completed` on this
   run's build, and every unit after.

## Cost analysis

Reconciled from `events.jsonl` `attempt_outcome` events against each unit's
`planned_cost_usd`. Gate 1's units plan **20.00** (T01–T03 9.50, this close 4.50, G1-PLAN
6.00); `GATE-01.md` sets `cost_budget_usd: 12.00`, so on paper the gate's own plan exceeded
its budget by 8.00. `PLAN.md` plans 25.00 for the feature.

| unit | planned (USD) | actual (USD) | attempts (outcomes) | duration (s) |
| --- | --- | --- | --- | --- |
| T01 | 3.50 | 0.4186 | 1 (passed) | 124.8 |
| T02 | 3.50 | 0.4083 | 1 (passed) | 141.9 |
| T03 | 2.50 | 0.5963 | 3 (no_deliverable_files ×2, passed) | 210.7 |
| T01–T03 | 9.50 | **1.4231** | 5 recorded | 477.4 |
| G1-CLOSE-INTERMEDIATE (this attempt) | 4.50 | not yet recorded | 1 | — |
| G1-PLAN | 6.00 | not dispatched | 0 | — |

The five recorded attempts spent $1.42: 15.0% of the $9.50 planned for them, 11.9% of
`cost_budget_usd`. This close's attempt is written when the driver ends it, so the total
excludes it. All five attempts ran on `sonnet`, effort `medium`.

**T03's record understates it.** Its `task_completed` says `cumulative_cost_usd: 0.357594`
and `attempts_lifetime: 1`: the operator's re-arm reset its front matter to `attempts: 0` with
`re_arm_count` still 0, so the first dispatch's two attempts ($0.1213 + $0.1173 = $0.2387) are
in `events.jsonl` but not in that payload. The table uses the events.

**Not in `events.jsonl`.** The three broad runs and the arm predicate are the driver's, with no
model session. The three operator commits (`9b2756a3` re-scoping T03, `a8f67964` reopening
after the timeout, `1a2ab543` fixing the four tests) were made outside the driver; their cost
is unrecorded.

**Where the wall clock went.** First dispatch 17:44:54 to this close's dispatch 20:31:40 is
2 h 46 m 46 s (10,006 s). Unit attempts: 477 s (4.8%). Broad runs: about 4,701 s (47%: 1,800 +
1,072.7 + 1,828.2). Waiting on a person: 89 s for T03's block, about 73 min after the first
broad run's timeout (18:25:05 to the 19:38:00 restart), and about 5 min after the second
(19:55:53 to 20:01:12).

### Failure-class breakdown

| class | unit / event | count | cost (USD) | what it was |
| --- | --- | --- | --- | --- |
| `guard_refusal` (`no_deliverable_files`) → `deterministic_refusal_repeat` | T03 attempts 1–2 | 2 | 0.2387 | T03 correctly stopped on its escalation trigger (front matter `started_at` is rewritten on every dispatch, so it cannot time retries across runs) but wrote the block as plain text, not a fenced `result` block. The driver could not read it, so the no-deliverables guard fired twice and escalated. The operator re-scoped T03 to read the first `task_started` event (`9b2756a3`) and re-armed it; it passed first time |
| broad-run `tests` timeout | gate 1 broad run 1, 18:25:05 | 1 | $0.00 | 1800 s ceiling under load average 12–21, no failing test; operator reopened |
| broad-run `tests` failure | gate 1 broad run 2, 19:55:53 | 1 | $0.00 | four pre-existing tests pinned to the old surfaces (three scaffold tree lists, one status-file byte oracle) that no unit's narrow tier selected; fixed in `1a2ab543` |
| `coverage` `no_gate_marker` | broad runs 1 and 2 | 2 | $0.00 | rode along with the `tests` failure; clean in run 3 |

## Lessons promoted

Four rules went to `.specfuse/LEARNINGS.md` under `FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE`:
a unit that packages a new doc or adds a key to a byte-compared driver file names the tests that
pin the old shape; a block must be a fenced `result` block; a plan that fixes an identifier's
format and its uniqueness checks the format is unique under the oracle's own conditions; a
clause that says "while X runs, through `run()`" names the fixture that reaches X.

## Retrospective

**What went well.** Three units, five attempts, $1.42 against $9.50. The walking skeleton
held: T01 created the oracle with clauses 3 and 4 skipped by owner and both owners removed
their skips. T03's escalation trigger did its job: it caught a false premise in the plan
(front matter `started_at` as the first dispatch) instead of shipping a `wall_seconds` that
would have been wrong for every retried unit. The feature now reports on itself: this close's
own STATUS.json is the contract, live.

**What did not.** T03's honest block cost two refused attempts because it was not fenced. The
narrow tier again missed tests that pin old bytes and old tree lists; the broad run caught them,
at the price of a run of more than 17 minutes. Two of three broad runs went to a person; one of
them was the machine's load, not the code. T01 chose a `run_id` format the plan did not say,
without saying so.
