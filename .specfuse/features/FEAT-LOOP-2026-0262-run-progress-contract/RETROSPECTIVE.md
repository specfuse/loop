# Retrospective — FEAT-LOOP-2026-0262

## Gate 1

Intermediate close of gate 1 (contract and liveness: handoff items 1, 2, 5). Three
loop-dispatched implementation units (T01–T03). This session re-ran every oracle fresh,
annotated `GATE-01-CRITERIA.md`, answered the report-only question, wrote the changelog
fragments, promoted the gate's lessons and wrote this section.

### Gate 1 measurements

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

## Gate 2

Intermediate close of gate 2 (STATUS.json carries the plan, the next stop point and an ETA).
Four loop-dispatched implementation units (T04–T07). This session re-ran every oracle fresh,
annotated `GATE-02-CRITERIA.md`, re-ran the ETA backtest, read the driver diff of the gate,
answered the two load-bearing questions, wrote the changelog fragments, promoted the gate's
lessons and wrote this section. It also found one defect in the new `halt_at` key, live, in its
own STATUS.json (see "Live observation" below and Finding 1).

### Gate 2 measurements

Every command below was run in this session from the repository root with the checkout's
`.venv` active, exit codes read directly. HEAD was `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
plus this close's own uncommitted edits (this file, `GATE-02-CRITERIA.md`,
`.specfuse/LEARNINGS.md`, three `changelog.d/` fragments). None of those touch a path in any
criterion's `covers:`. Test commands ran outside the sandbox (`loop.run()` writes under the
user's Claude config directory). The machine was heavily loaded throughout: load average 60–80.

No git command was run. "The gate diff" for the driver was read without git, from the driver's
own pinned builds still on disk: the pin taken when gate 2's run started (tree `48e200ff…`,
20:51:58, before T04) against the working tree, which is byte-identical to this close's own
pin (tree `f665fea5…`, `diff -q` silent for `loop.py` and `progress.py`). For the test files the
gate diff was read from the driver-recorded `files_touched` of every attempt (computed from each
squash diff) and the file's modification time.

### feature_oracle: PASS

Command: `python3 -m unittest tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract -v -b`
(exit 0): `Ran 63 tests in 103.804s` / `OK`, no `skipped=` marker.
`grep -c "unittest.skip"` prints `0` for each of the three modules: T04 created
`tests/test_status_plan_contract.py` with `TestPlanAndHaltAt` and `TestEta` skipped by owner,
and T06 and T07 each removed their own. No skip survives to the close.

| module / class | DoD clause | tests |
| --- | --- | --- |
| `test_halt_decisions_pinned` (P1–P8, eight classes) | 1 | 18 |
| `TestPlanAndHaltAt` | 3 | 4 |
| `TestOtherKinds` | 3 | 5 |
| `TestSameCodeNotACopy` | 2, 3 | 9 |
| `TestEta` | 4 | 5 |
| `test_status_contract` (gate 1's, incl. `TestReportOnly`, `TestDocumentedKeys`) | 5 | 22 |

### Per-criterion oracles (20 criteria, `GATE-02-CRITERIA.md`)

carried forward: 0 criteria, re-measured: 20

All twenty were `unverified` on entry. Each now records its oracle command, `kind: narrow`,
`state: pass`, `attempt: 1` and `proved_at_sha` `9fe40d5b…`.

| criterion | oracle | ran |
| --- | --- | --- |
| T04#1 | `tests.test_halt_decisions_pinned -v` | 18 tests, OK: P1 ×2, P2 ×2, P3 ×2, P4 ×2 (with the no-budget control), P5 ×2, P6 ×3 (`review`, `supervised`, absent), P7 ×2, P8 ×3; each docstring names its pin and fixture |
| T04#2 | `TestP7AutoArm` | 2 tests, OK: clean predicate arms, `judge_editing` hit arms nothing |
| T04#3 | the pinned module | 18 tests, OK. The pins passed on the pre-extraction tree (T04's own `feature_oracle`, 21:20:40, on a pin with no `stop_rules.py`), so they pin what the code did. T04's result block carries no `notes`; see "did NOT verify" 2 |
| T04#4 | `time -p` the pinned module | `Ran 18 tests in 36.792s` at load average 80 (< 60 s). T04's notes do not record its own measurement; its attempt's narrow `tests` gate took 10.4 s |
| T04#5 | `tests.test_status_plan_contract` | 23 tests, OK; both classes exist; the placeholders' skips are gone by design (T06, T07) |
| T05#1 | the pinned module + `shasum -a 256` | 18 tests, OK; `b8f53d7c…1db9` (see the pinned-decision question below) |
| T05#2 | `TestDriverCallsStopRules` | 5 tests, OK (AST scan of `run` + positive-control snippet) |
| T05#3 | `tests.test_stop_rules` | 49 tests, OK |
| T05#4 | `test_status_contract test_arm_wiring test_human_work_unit test_gate_budget_post_dispatch` | 42 tests, OK |
| T06#1 | `TestPlanAndHaltAt.test_review_dial_stops_at_gate_end_and_needs_a_person` | OK |
| T06#2 | `TestPlanAndHaltAt.test_auto_dial_with_a_clean_predicate_arms_the_next_gate` | OK |
| T06#3 | `TestSameCodeNotACopy` | 9 tests, OK (seven monkeypatched functions, the literal-comparison scan and its positive control) |
| T06#4 | `TestOtherKinds` | 5 tests, OK (`arm`, `human`, `budget`, `blocked`, `done`) |
| T06#5 | `TestDocumentedKeys` | 6 tests, OK, incl. `test_keys_the_gate_adds_are_written_in_the_collecting_run` |
| T06#6 | the six-module command | see below |
| T07#1 | `TestEta` | 5 tests, OK |
| T07#2 | `tests.test_eta` | 20 tests, OK |
| T07#3 | `python3 scripts/eta_backtest.py` | exit 0, both sections printed (numbers below) |
| T07#4 | `cmp` doc vs packaged copy + the reverse-direction test | `cmp` exit 0; OK |
| T07#5 | the six-module command | see below |

T06#6 and T07#5 (174 and 150 tests) were first run concurrently with T05#4, at load average
about 79. Each failed one test, the same one:
`test_parallel_dispatch_oracle.TestObservable.test_clause`, `AssertionError: 8.313 != 6.0 within 0.6000000000000001 delta`
(a stub session meant to take 2 s took 3.3 s). That assertion times wall-clock sleeps;
`TestObservable` run alone passed (2 tests, OK), and both commands were re-run serially:
T07#5 serially: `Ran 150 tests in 374.166s` / `OK`. T06#6 serially: failed again on the same
test, another assertion (`AssertionError: 6.43 not less than 6.212`, batch `wall_seconds` against
the sum of session times); run a third time, alone: `Ran 174 tests in 493.932s` / `OK`. In all,
`test_clause` ran nine times in this session at load average 26–95 and failed four (run alone
three times it failed once, `7.783 not less than 6.577`); it passed in both of
gate 2's broad runs. Every other test in both commands passed every time. Both criteria are
recorded `pass` on their last run, with this flakiness carried as Finding 5.

### Broad run (the driver's, not re-run here)

`events.jsonl` has two `broad_run_result` events for gate 2, plus one baseline probe:

1. 21:14:43, baseline probe between T04's first and second attempts: every gate green,
   `tests` 1151.2 s. Not a broad run of the gate; it cost 20 minutes of wall clock.
2. 22:27:31, `ok: false`, `duration_seconds: 1763.208`: `tests` `(failures=2,` in 1706.1 s;
   `coverage` rode along as `no_gate_marker`. The two failures (read from the gate log):
   `test_judge_path_registry`: `'stop_rules.py' 'eta.py' : new module(s) under specfuse/loop/ are in neither JUDGE_MODULES nor NON_JUDGE_MODULES`;
   and `test_caller_check_ratchet`: `progress_outlook_inputs (specfuse/loop/loop.py)` had no
   caller outside `tests/` visible to the ratchet. Neither test was in any unit's narrow tier.
   The operator fixed both in `1f69c3a7` (classified `stop_rules.py` as a judge module because
   `gate_end_arms` decides an arm, `eta.py` as non-judge with its reason; made the driver call
   `progress_outlook_inputs` directly) and reopened (`62a54d8c`).
3. 23:02:33, `ok: true`, `failing: []`, on the tree in `GATE-02.md`'s `broad_run:` block,
   `duration_seconds: 1785.305`; `tests` `Ran 6057 tests in 1663.800s` / `OK (skipped=4)`;
   coverage `TOTAL 22503 1607 93%`.

### Live observation on this run

The driver running this close started at 22:32:47 on a build that includes T04–T07 (pin
`f665fea5…`, identical to the working tree). Its `work/STATUS.json`, read at 23:17 UTC during
this session, carried every gate 1 key, then `plan`, `halt_at`, `eta` last; `activity: close`;
`updated_at` fresh. `plan` was correct: gate 1 `passed` with five `done` units, gate 2 `open`
with T04–T07 `done`, this close `in_progress`, G2-PLAN `pending`, gate 3 with G3-CLOSE `draft`.

**`halt_at` was wrong.** It read
`{gate: 2, kind: blocked, unit: FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE, units_left: 0, arms_next: null, needs_person: true, reason: "a unit can never finish"}`
and `eta: null`. If every remaining unit passes, this run actually reaches gate 2's end under
`autonomy_default: review`: `gate_end`, `units_left: 2`, `arms_next: false`,
`needs_person: true`. Reproduced in this session with the driver's own functions:
`progress._compute_outlook(loop.progress_outlook_inputs(<this feature>))` returns the `blocked`
value above; the same inputs with the one `in_progress` status read as `pending` return the
`gate_end` value.

Cause, read from the code: `Backend.set_wu(wu, "status", "in_progress")` at every dispatch calls
`_progress.refresh_outlook()`, and `stop_rules` counts only `pending`/`ready` as dispatchable
(`DISPATCHABLE`), so `blocked_stop` finds the running unit (and anything depending on it)
neither `done` nor `abandoned`. The value then holds until that unit's outcome is written. So
**for the whole of every attempt**, which is most of a run's wall clock, `halt_at` says
`blocked` and `needs_person: true`, and `eta` is `null`. Between attempts it is right.

What it does not affect: any driver decision. The driver calls `blocked_stop` after its dispatch
loop, where no unit is `in_progress`, and it never reads STATUS.json (`TestReportOnly`). The 18
pins are green and unedited. So this is not either escalation trigger (no pinned decision
changed; no existing key changed meaning; `halt_at` is new in this gate). It is a defect in what
DoD clause 3 promises a reader, missed because the oracle read STATUS.json only before the first
dispatch and after the run. It is recorded here and carried to gate 3 as a fix (Finding 1),
rather than fixed by this close, which may not touch `specfuse/`.

### Definition of done, clause by clause

| clause | proven by | result |
| --- | --- | --- |
| 1. Decisions pinned: P1–P8 through `loop.run()`; green before T05; byte-identical at the close | `tests/test_halt_decisions_pinned.py`, 18 tests, each naming pin and fixture (`write_armable_feature`); T04's `feature_oracle` green at 21:20:40 on pin `0ad13c4f…`, which has no `stop_rules.py`; byte identity below | proven |
| 2. One copy of the rules: each pin decided in `stop_rules.py`, called at the old site; `stop_rules` imports nothing from `progress`, reads no STATUS.json | the pin diff of `loop.py`: exactly 15 lines removed, each a decision expression (`gate_spent_usd(...) >= budget`, the `ready()` comprehension, `next(g ... != "passed")`, the `draft` check, the budget halt, the `human` check, the `stranded` list, the `auto`/`would_arm` test, `gate is gates[-1]`), each replaced by a `stop_rules` call; `TestDriverCallsStopRules`; `stop_rules.py` imports only `__future__` and `dataclasses`; `stop_rules` is in `TestReportOnly`'s `VERDICT_MODULES` | proven. One widening, not a change: `terminal_gate` also accepts a gate equal by number to the last one, for plain-data callers; inside `run()` the gate comes from the same list, so identity holds as before |
| 3. `plan` and `halt_at`; documented with packaged copy; `halt_at` = `stop_rules.next_stop`; the oracle scenario and its positive control | `TestPlanAndHaltAt` (scenario: first write says gate 2 `gate_end`, `arms_next: false`, `needs_person: true`, `eta.to` `"gate 2"`; run dispatches exactly `units_left`, gate 2 `awaiting_review`, gate 3 drafts untouched, no `gate_auto_armed`; positive control under `auto` arms gate 3); `TestSameCodeNotACopy` (each composed function monkeypatched moves `halt_at`); `TestOtherKinds`; `TestDocumentedKeys`; `cmp` exit 0 | proven in the tests, **defective live**: during every attempt `halt_at` reads `blocked` (above). Finding 1 |
| 4. `eta` from the ported estimator; range from the backtest on this repo; `--watch` shows it | `TestEta`, `tests.test_eta` (pause gaps, four-sample fallback to `repo`, `0.2 × mean` floor, `since` only while live, replay with a known answer and the no-look-ahead control, `test_watch_text`); T07's two watch-line tests in `tests/test_run_progress.py`; backtest re-run below | proven. Live it inherits clause 3's defect: `null` during every attempt |
| 5. Report only; existing keys and fields keep name and meaning; existing tests unchanged except forced edits, each named | `TestReportOnly` with `stop_rules` added; `eta.py` classified non-judge in `arm_eval.py` with the reason "decides no stop, and no arm/close/merge verdict reads it"; `progress.py`'s only changed pre-existing line is its import, extended with `eta` and `stop_rules`; everything else is added; the two questions below; the clean broad run | proven; the edited tests are named below |

### Did any pinned decision change?

**No.** `tests/test_halt_decisions_pinned.py` is byte-identical from T04's squash to this close:

- Its modification time is 2026-12-24 21:19:20 UTC, inside T04's passing attempt
  (21:17:46–21:20:40) and before that attempt's squash; nothing has written it since.
- No later attempt's driver-recorded `files_touched` (computed from the squash diff) contains it:
  T05 touched `loop.py`, `stop_rules.py`, `tests/test_status_contract.py`,
  `tests/test_stop_rules.py`; T06 and T07 (both attempts) touched neither it nor anything under
  its name. It is in T05's and T06's Do-not-touch, and T05 reports never writing it.
- The operator commits after T04 (`1f69c3a7`, `62a54d8c`, `66cbcea2`, `9fe40d5b`) were not read
  as diffs (no git in a close); the modification time rules out a content change by any of them.
- SHA-256 now: `b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9`; the 18 tests
  pass on this tree and passed on T04's.

The escalation trigger does not fire.

### Did any existing STATUS.json key or event payload field change name or meaning?

**No.** Read from the pin diff (pre-gate-2 driver against this tree), not from the units'
reports.

STATUS.json: `progress.py`'s only changed pre-existing line is its `from . import` line, which
gains `eta` and `stop_rules`; no line that sets a gate 1 key changed. The three new keys `plan`, `halt_at`, `eta` are
serialized **after** `stop_reason` (live file above), so gate 1's key order is unchanged. The
serial-run byte oracle (`TestObservable.test_clause` in `tests/test_parallel_dispatch_oracle.py`)
still byte-matches every old key's value and order once the contract keys are set aside; it
passed alone and in the clean broad run. Two meaning notes for readers, neither a change to an
existing key: a status write now also happens whenever a unit's or gate's status is written
(the outlook refresh rewrites the file), so `updated_at` can move slightly more often; and
heartbeat writes repeat the last `plan`/`halt_at`.

Event payloads: none of the 15 removed `loop.py` lines builds an event, and none of the 98
added lines adds or renames a payload field (grep of the diff for payload construction finds
only the outlook's own dicts). `stop_rules.py` and `eta.py` write no events. On this repo's own
trail, the events written by the T04–T07 build (after the 22:32:47 pin) have the same payload
keys as the same event types before gate 2; the only set difference is `selection`, absent from
broad-phase `gate_result` events by design. That live sample is small (broad run, gate results,
session start), so the code diff is the main evidence.

Existing tests edited (clause 5 asks each to be named):

- `tests/test_parallel_dispatch_oracle.py` `TestObservable`: `plan`, `halt_at`, `eta` join the
  `contract` tuple that is asserted present and then set aside before the byte comparison
  (T06, T07). No assertion removed.
- `tests/test_status_contract.py` (gate 1's module): `stop_rules` added to `VERDICT_MODULES`
  (T05); `TestDocumentedKeys` gains the reverse-direction test for the three new keys (T06, T07).
- `tests/test_run_progress.py`: two watch-line tests added (T07 attempt 2); no existing test
  edited, per T07's report (not diffed here).
- `tests/test_halt_decisions_pinned.py`, `tests/test_status_plan_contract.py`,
  `tests/test_stop_rules.py`, `tests/test_eta.py`: new in this gate.

### ETA backtest, re-measured

`python3 scripts/eta_backtest.py`, exit 0, run in this session, beside T07's result notes:

| measure | T07 (21:58) | this close (23:18) |
| --- | --- | --- |
| interval points | 617 | 618 |
| median actual/estimate | 0.88 | 0.88 |
| 25th percentile | 0.56 | 0.56 |
| 75th percentile | 1.46 | 1.45 |
| coverage of adopted `[0.56, 1.46]` | 50% | 50% |
| `wall_seconds` section | insufficient (n=2) | insufficient (n=3) |

Adopted in `specfuse/loop/eta.py`: `ETA_LOW = 0.56`, `ETA_HIGH = 1.46`, against the hub's
×0.66 / ×1.44. The low end is wider (estimates here overshoot more often), the high end about
the same. The median, 0.88, is inside T07's 0.8–1.25 acceptance band, so the estimator ships
uncalibrated in the middle: an ETA here runs about 12% long at the median. The 75th percentile
moved by 0.01 with one more point; the constants were not changed by this close (it may not
edit `specfuse/`), and 1.46 against 1.45 is within noise.

### Consumer-visible contract changes

Each is a `changelog.d/` fragment tracing to `FEAT-LOOP-2026-0262`, written with
`python3 -m specfuse.loop.changelog_fragments add`:

- **Added: `plan`** — the entered gate and every gate with its status and units (id, status,
  type), as on disk; recomputed at run start, after each unit outcome and each gate status write.
- **Added: `halt_at`** — where this run stops if every remaining unit passes, with
  `kind` in `arm | human | budget | blocked | gate_end | done`, `units_left`, `arms_next`,
  `needs_person`. Not predicted: an attempt that escalates, a failing broad run, the
  driver-restart halt, the terminal judge-editing stop; and only this run (one process runs one
  gate). The fragment states the `in_progress` defect as a known issue on this branch.
- **Added: `eta`** — mid/lo/hi seconds, `to`, `basis`, `samples`, or `null` where nothing is
  estimable or a person is waited on; range from this repo's backtest; shown by `--watch`.

No removals or renames. New keys come last in the file.

### Open questions from `GATE-02.md`

1. **Should `wall_seconds` feed the ETA?** Measured: `insufficient (n=3)` (T07 saw n=2), far
   from the 30 points T07's block needed. Carried to gate 3 by name, for G3-CLOSE to re-run the
   backtest, and to the PLAN post-merge checklist as `GATE-02.md` planned.
2. **"This run's stop" or "the next person's turn"?** Answered for gate 2 at arming: `halt_at`
   is this run's stop with `arms_next` and `needs_person`. Whether the hub also wants the next
   human stop across gates is carried to gate 3 by name; it waits on the hub's reading.
3. **`arms_next` before the next gate is drafted** — answered: `null` under `auto`,
   `test_auto_dial_without_next_drafts_reports_null` pins it.
4. **Unforeseeable stops** — answered as a contract (the doc's `halt_at` section names them);
   reporting them when they happen is carried to gate 3 by name (its stop notification).
5. **Doc reverse direction for gate 1's keys** (`batch_sessions`, non-null `stop_reason`) —
   gate 2 asserts it for its own three keys only. Carried to gate 3 by name, still unowned.
6. **`run_id`'s format** — answered: PLAN decision 5 amended to "opaque; currently
   `<feature_id>@<run start, UTC, with microseconds>-<pid>`"; code unchanged.
7. **The broad `tests` gate's ceiling** — answered: `timeout_seconds: 2700` in
   `.specfuse/verification.yml`. Gate 2's broad `tests` ran 1706.1 s and 1667.6 s, both under
   the old 1800 s too, at heavy load.

### Findings for G2-PLAN

1. **Fix `halt_at` during an attempt** (must land in gate 3, before merge). `next_stop`, or the
   inputs `progress_outlook_inputs` gathers, must treat an `in_progress` unit as one that will
   pass (dispatched, not stranded). Which side is a design choice: changing `stop_rules`
   changes a judge module and needs the pins re-run unedited; mapping `in_progress` to
   `pending` in the gathered inputs keeps `stop_rules` untouched but is a status comparison
   outside `stop_rules`, which T06's literal-comparison scan forbids in `progress.py` (the
   gatherer lives in `loop.py`). The oracle must sample STATUS.json **while an attempt runs**
   (inside the stub session) and assert `kind: gate_end` and a non-null `eta` there, with the
   current tree failing it.
2. **Gate 3's notifications must read the fixed `halt_at`.** `GATE-02-REVIEW.md`'s constraint
   (gate 3's "where the run stops next" reads `halt_at` or calls `stop_rules`) holds; with
   Finding 1 unfixed, every notification sent mid-attempt would say `blocked`.
3. **Any gate 3 unit that adds a module or public driver function lists
   `tests.test_judge_path_registry` and `tests.test_caller_check_ratchet` in `runs_tests:`.**
   This gate repeated a lesson already in LEARNINGS and paid a 29-minute broad run for it.
4. **Any oracle module gate 3's `feature_oracle` names exists from gate 3's first unit**,
   skipped by owner (T04's first two attempts).
5. **`tests/test_parallel_dispatch_oracle.py` `TestObservable.test_clause` is load-flaky.** It
   asserts a three-member batch's `wall_seconds` is below the sum of 2 s stub sessions and that
   the sum is within 10% of 6 s; four of nine runs here failed at load average 26–95. Whether
   gate 2 made it worse is not established: every unit or gate status write now also re-reads
   the plan for `plan`/`halt_at` (`progress_outlook_inputs` measured 0.18–0.31 s per call on this
   feature at that load), which lengthens a batch's serial bookkeeping. Gate 3 should measure
   the test on the pre-gate-2 driver against this one before choosing between a looser bound
   and a cheaper refresh; the broad run passed it twice.

### What the loop did NOT verify

1. **`halt_at` and `eta` while an attempt runs.** Reason: no test samples STATUS.json inside a
   stub session; the close found the defect live instead. Where it gets checked: gate 3's fix
   (Finding 1) and its oracle.
2. **T04#3's and T04#4's "the result block's `notes` says …" halves.** Reason: T04's recorded
   result block is `status: complete` with no `notes`, so neither a surprise list nor T04's own
   runtime measurement exists. The substance was re-measured here (the pins passed on the
   pre-extraction tree, so they pin what the code did; the module ran in 36.8 s). Where it gets
   checked: nowhere further; nothing in T04's tests asserts a "should".
3. **The operator commits' diffs** (`1f69c3a7`, `62a54d8c`, `66cbcea2`, `9fe40d5b`). Reason: a
   close runs no git. The driver part of them is inside the pin diff read above; the
   pinned-test question is settled by modification time. Where it gets checked: the gate review
   and the merge-time judge, which read the full gate diff.
4. **`tests/test_run_progress.py` existing tests unedited.** Reason: no diff of test files
   without git; T07 reports adding two tests only. Where it gets checked: the gate review.
5. **The cross-gate "next person's turn"** (open question 2). Reason: not built by design.
   Where it gets checked: the hub's reading of gate 2.
6. **Whether gate 2 slowed batch bookkeeping** (Finding 5). Reason: comparing the flaky
   `test_clause` against the pre-gate-2 driver needs that tree; this close ran the test only on
   the current one. Where it gets checked: gate 3.
7. **`eta` accuracy on a real run.** Reason: during this run the defect made `eta` `null` for
   every attempt, so no live ETA was observed against its outcome. Where it gets checked: after
   Finding 1, the first real gate run, and G3-CLOSE's backtest re-run.

## Cost analysis

Gate 2's own section. Reconciled from `events.jsonl` `attempt_outcome` events against each
unit's `planned_cost_usd`. Gate 2's units plan **25.00** (T04–T07 14.50, this close 4.50,
G2-PLAN 6.00); `GATE-02.md` sets `cost_budget_usd: 31.00`. `PLAN.md` now plans 50.00 for the
feature (raised at gate 2's arming).

| unit | planned (USD) | actual (USD) | attempts (outcomes) | duration (s) | model |
| --- | --- | --- | --- | --- | --- |
| T04 | 3.00 | 1.4920 | 3 (failed ×2 → `spinning_signature_repeat`; re-armed: passed) | 460.3 | sonnet / medium |
| T05 | 4.50 | 2.1811 | 1 (passed) | 676.9 | opus / high |
| T06 | 3.50 | 1.0583 | 1 (passed) | 696.6 | sonnet / medium |
| T07 | 3.50 | 0.9343 | 2 (`produces_not_in_diff`, passed) | 872.8 | sonnet / medium |
| T04–T07 | 14.50 | **5.6658** | 7 recorded | 2706.7 | |
| G2-CLOSE-INTERMEDIATE (this attempt) | 4.50 | not yet recorded | 1 | — | opus / high |
| G2-PLAN | 6.00 | not dispatched | 0 | — | |

The seven recorded attempts spent $5.67: 39.1% of the $14.50 planned for them, 18.3% of
`cost_budget_usd`. This close's attempt is written when the driver ends it.

**Gate 1, settled.** Gate 1's section could not include its own close or G1-PLAN. From
`events.jsonl` and front matter: G1-CLOSE-INTERMEDIATE $2.8555 (648.0 s), G1-PLAN $2.6631
(481.0 s). Gate 1's total is $6.9417 against its planned $20.00. Feature total recorded so far:
**$12.6075** of $50.00.

**T04's record understates it.** Its `task_completed` says `cumulative_cost_usd: 0.537163`
and `attempts_lifetime: 1`: the operator's re-arm reset its front matter, so the first
dispatch's two attempts ($0.5827 + $0.3721 = $0.9548) are in `events.jsonl` but not in that
payload (the same pattern as T03 in gate 1). The table uses the events.

**T06's token counts are not credible.** Its one attempt records `cost_usd: 1.0583` with
`input_tokens: 2`, `output_tokens: 69`, `cache_read_input_tokens: 131244`: a 697 s session that
wrote `stop_rules`-backed `plan`/`halt_at`, the doc and four test files cannot have emitted 69
tokens. The cost figure is used as recorded; the token fields look like one turn's usage, not
the session's. Not investigated further here.

**Not in `events.jsonl`.** Two broad runs, one baseline probe and the arm predicate are the
driver's, with no model session. The operator's work (T04's re-scope and skeleton move, the
registry/ratchet fix `1f69c3a7`, the reopen) was done outside the driver; its cost is
unrecorded.

**Where the wall clock went.** Gate 2's run started 20:51:58; this close was dispatched at
23:02:34: 2 h 10 m 36 s (7,836 s). Unit attempts: 2,707 s (34.5%). The baseline probe between
T04's attempts: about 1,211 s (15.5%). Broad runs: 3,549 s (45.3%: 1,763.2 + 1,785.3). Waiting
on a person: 48 s after T04's escalation, 316 s after the failed broad run (4.6%). The two
broad runs plus the probe are 61% of the gate; the four units' work is a third.

### Failure-class breakdown

| class | unit / event | count | cost (USD) | what it was |
| --- | --- | --- | --- | --- |
| `other` (`feature_oracle` `ModuleNotFoundError`) → `spinning_signature_repeat` | T04 attempts 1–2 | 2 | 0.9548 | The gate's `feature_oracle` imports `tests.test_status_plan_contract`, which the plan had T06 create; the driver runs the oracle on every attempt, so T04 could not pass. Operator moved the skeleton into T04 (criterion 5) and re-armed; it passed first time. Lesson promoted |
| `produces_not_in_diff` | T07 attempt 1 | 1 | 0.7472 | `tests/test_run_progress.py` was in `produces:` (gate 1's "name the tests that pin the old shape" lesson) but attempt 1 did not touch it. Attempt 2 added two watch-line tests ($0.19). The guard did its job |
| broad-run `tests` failure | gate 2 broad run 1, 22:27:31 | 1 | $0.00 | `test_judge_path_registry` (`stop_rules.py`, `eta.py` unclassified) and `test_caller_check_ratchet` (`progress_outlook_inputs`); no unit's narrow tier selects either. Operator fix `1f69c3a7`. Lesson (a recurrence) promoted |
| `coverage` `no_gate_marker` | broad run 1 | 1 | $0.00 | rode along with the `tests` failure; clean in run 2 |

## Lessons promoted (gate 2)

Three rules went to `.specfuse/LEARNINGS.md` under
`FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE`: every module a gate's `feature_oracle` names exists
from the first unit on, skipped by owner; a report that predicts the driver's next stop treats a
running unit as one that will pass, and its oracle samples a write taken during an attempt; and
the module-registry rule of `FEAT-LOOP-2026-0247/G1-CLOSE` recurred, so units that add a module
or public driver function list the two registry tests in `runs_tests:`.

## Retrospective (gate 2)

**What went well.** Pin-then-extract worked as designed: T04 pinned 18 decisions on the old
code, T05 moved them into `stop_rules.py` replacing exactly 15 decision lines, and not one pin
was edited or went red. `halt_at` is literally the driver's own functions, and the tests prove
it by monkeypatching each one. The backtest re-measured cleanly (median 0.88, quartiles 0.56 /
1.45–1.46) and the adopted range covers half the points, as documented. Seven attempts cost
$5.67 against $14.50.

**What did not.** The feature's whole point is that a coordinator can trust STATUS.json, and
for the part of the run that matters most, while a unit works, `halt_at` says `blocked` and
`needs_person: true`. The tests could not see it because none reads the file mid-attempt; this
close found it only by reading its own live file. The plan put an oracle module in T06 that
every earlier unit's exit check imports, costing two attempts and a 20-minute probe. And a
lesson already in LEARNINGS (classify new modules) was not applied, costing a 29-minute broad
run and a person. Broad runs and probes were 61% of the gate's wall clock.

## Gate 3

Terminal close of gate 3 (a coordinator hears about a run as it happens). Five
loop-dispatched implementation units (T08–T12). This session re-ran the gate's
`feature_oracle` and every per-criterion oracle fresh, re-ran two positive controls itself
(T08's on the pre-fix `next_stop`, T12's forced-serial batch), re-measured T12's rule, read the
driver diff of the gate from the driver's own pinned builds, read its own STATUS.json live
three times, re-ran the ETA backtest, annotated `GATE-03-CRITERIA.md`, wrote the changelog
fragments, promoted the gate's lessons and wrote this section.

## Measurements

Gate 3's measurements (this terminal close). This heading is `##`, and gates 1 and 2's are
renamed "Gate 1 measurements" / "Gate 2 measurements", because the judge's evidence bundle and
`specfuse lint --closing` both slice the *first* heading named "Measurements" in this file: with
three `### Measurements` headings, both read gate 1's (see Finding 1 below). Everything from here
to `## Cost analysis` is gate 3's evidence.

Every command below was run in this session from the repository root with the checkout's
`.venv` active, exit codes read directly. HEAD was `495649b8159776568e84e9397a465252aecf21bf`
plus uncommitted edits that touch no path in any criterion's `covers:`: the driver's own
(`WU-90-gate-3-close.md`, `events.jsonl`) and this close's (this file, `GATE-03-CRITERIA.md`,
`.specfuse/LEARNINGS.md`, three new `changelog.d/` fragments and one corrected sentence in gate
2's `halt_at` fragment). Test commands that drive `loop.run()` ran outside the sandbox (its
preflight writes under the user's Claude config directory). Load average 6–16 throughout,
far below gate 2's 60–95.

carried forward: 0 criteria, re-measured: 19

No git command was run. "The gate diff" for the driver was read from the driver's pinned
builds on disk: the pin taken when gate 3's run started (tree `f3cca254…`, 01:25:24, before
T08) against this close's pin (tree `c3bdd14d…`, 23:28:29); `diff -rq` between this close's pin
and the working tree's `specfuse/loop/` is silent, so the pin is the tree. For test files the
gate diff was read from each attempt's driver-recorded `files_touched` (from the squash diff)
and modification times.

### feature_oracle: PASS

Command: `python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b`
(exit 0, 53 s wall): `Ran 83 tests in 52.765s` / `OK`, no `skipped=` marker.
`grep -c "unittest.skip"` prints `0` for each of the four modules: T08 created
`tests/test_progress_push_contract.py` with three classes skipped by owner, and T09, T10 and
T11 each removed their own. No skip survives to the close, so the oracle is not hollow.

| module / class | DoD clause | tests |
| --- | --- | --- |
| `TestHaltAtDuringAttempt` | 1 | 1 |
| `TestEventCommand` | 2 | 6 |
| `TestWatchJson` | 3 | 5 |
| `TestHerdrWithoutTty` | 4 | 4 |
| `test_halt_decisions_pinned` (P1–P8) | 1, 5 | 18 |
| `test_status_plan_contract` (gate 2's four classes) | 5 | 23 |
| `test_status_contract` (gate 1's, incl. `TestReportOnly`, `TestDocumentedKeys` with T12's additions) | 5 | 26 |

The second command, the modules the units' criteria name outside the oracle:
`python3 -m unittest tests.test_stop_rules tests.test_progress_events tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_run_progress tests.test_notify tests.test_herdr tests.test_scaffold_data_in_sync tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_eta -b`
(exit 0, 40 s): `Ran 243 tests in 40.010s` / `OK`. It includes the two registry tests gate 2's
broad run tripped on (Finding 3); both are green with `progress_events.py` classified
non-judge in `arm_eval.py` ("runs the project's event command; no verdict reads it").

### Per-criterion oracles (19 criteria, `GATE-03-CRITERIA.md`)

All nineteen were `unverified` on entry. Each now records its oracle, `kind: narrow`,
`state: pass`, `attempt: 1` and `proved_at_sha` `495649b8…`.

| criterion | oracle | ran |
| --- | --- | --- |
| T08#1 | feature oracle, `TestHaltAtDuringAttempt` | OK: samples taken inside the stub session during T11 and T12 of `write_three_gate_feature` (`review`, `seed_completions(fdir, 5)`) read `{gate: 2, kind: gate_end, arms_next: false, needs_person: true}`, `units_left` 2 then 1, `eta` non-null with `to: "gate 2"`, the running unit `in_progress` in `plan` |
| T08#2 | `/tmp/claude/g3m/t08_old_next_stop.py`: the same test with `stop_rules.next_stop` replaced by the one in pin `f3cca254` (no `IN_PROGRESS`) | 1 test, 1 failure, as required: `AssertionError: {'gate': 2, 'kind': 'blocked', 'arms_next': None, 'needs_person': True} != {'gate': 2, 'kind': 'gate_end', 'arms_next': False, 'needs_person': True}`, the line T08's notes quote. Re-run here, not inherited |
| T08#3 | feature oracle + `shasum -a 256` + second command | 18 pins OK; SHA-256 below; `TestNextStopWithRunningUnits` has `test_running_unit_is_counted_and_passes`, `test_running_unit_does_not_hide_a_real_block`, `test_driver_view_still_excludes_running_units` (plus a budget-brake and a no-mutation test), all OK |
| T08#4 | second command | `test_parallel_batch_of_running_units`, `test_only_running_units_left` OK |
| T09#1 | feature oracle, `TestEventCommand` | `test_passing_gate_sequence_and_halt_at`, `test_retry_carries_attempt_two`, `test_blocked_unit_then_halted_stop` OK, through `loop.main()` over the real `run()` |
| T09#2 | feature oracle, `TestEventCommand` | `halt_at` compared with STATUS.json read in-session and after the gate write; `test_halt_kind_follows_a_patched_next_stop`; `test_no_stop_rules_import_and_no_status_literal` and its positive control `test_the_scans_flag_a_planted_import_and_comparison`, OK |
| T09#3 | second command, `tests.test_progress_events` | OK (failing/missing/hung command, emit under 50 ms, kill on timeout, coalescing, drain bound) |
| T09#4 | second command | `test_agent_policy_schema` (string accepted, non-string an error) and `test_agent_policy_key_ownership` OK; the latter's mtime is 2026-08-15, untouched |
| T09#5 | second command | `test_run_progress` (incl. `TestStopNotification`) and `test_notify` OK; neither is in any gate 3 attempt's `files_touched` |
| T10#1 | feature oracle, `TestWatchJson.test_live_through_a_real_run` | OK |
| T10#2 | `TestWatchJson.test_no_line_per_beat` | OK (ten beat-only rewrites, one line; `halt_at` change, one more) |
| T10#3 | `TestWatchJson.test_stale_then_fresh` | OK |
| T10#4 | the two exit-code tests + `test_run_progress`'s `TestWatch` | OK; `test_run_progress.py` in no gate 3 `files_touched` (T10 dropped it from `produces:`) |
| T11#1 | feature oracle, `TestHerdrWithoutTty` | 4 tests OK: hint once, working opener (no hint, same bytes), forced without `HC_TERMINAL_ID`, other owner |
| T11#2 | `test_scaffold_data_in_sync` + read of the doc | OK; the section has the command, `--bg`, `--hold`, `--rm` (and `--outlive-parent`), the three readings (`--watch --json`, `stop_reason`, `event_command`), and H1/H2 marked **unverified** |
| T11#3 | second command, `tests.test_herdr` | OK; mtime 2026-12-20, in no gate 3 `files_touched` |
| T12#1 | `/tmp/claude/g3m/measure_t12.py` (re-measurement, table below) | T12's result block names the branch (< 0.3 s, average 0.014 s) but carries **no `notes` and no table**; the docstring of `TestObservable` records load ≈ 10, 0.014 s inside the batch window, 0.012 s of it after the last session. Re-measured here; see "did NOT verify" 2 |
| T12#2 | `measure_t12.py` (5 runs) + `observable_x5_and_control.py` (5 runs of the class, then the control) | 10 consecutive `test_clause` passes at load 5.9–7.2; positive control: with `_scaffold` forced to `max_parallel_sessions=None` the test **errors** (`threading.BrokenBarrierError`: the three sessions can never all be running), so a serial batch cannot pass it; the failure comes from the barrier, before the wall-clock assertion is reached |
| T12#3 | feature oracle, `TestDocumentedKeys` | 10 tests OK, incl. `test_batch_sessions_and_stop_reason_are_documented`, `test_every_key_of_a_batch_status_is_documented`, `test_a_status_read_after_the_stop_has_a_documented_stop_reason`, and the positive control `test_positive_control_removed_doc_key_fails_the_batch_check` |

### Broad run (the driver's, not re-run here)

One `broad_run_result` for gate 3: 03:00:23, `ok: true`, `failing: []`, on the tree in
`GATE-03.md`'s `broad_run:` block, `duration_seconds: 985.546`; `tests` 931.7 s, every other
gate green (security, coverage, leak-scan, the five bats suites, the hooks). First time this
feature's broad run passed at the first try; gate 1 took three and gate 2 two. The driver then
fired `judge_editing_terminal` (T08 `stop_rules.py`; T09 `loop.py`, `agent_policy.py`,
`arm_eval.py`, `.specfuse/verification.yml` and `produces_driver_helper`), as `GATE-03.md`
predicted. The operator acknowledged it in this unit's `judge_edit_acknowledged` at 23:28:30
(`terminal_judge_editing_acknowledged`).

### Live reading: this close's own STATUS.json

This close runs on pin `c3bdd14d…`, which contains T08–T12. Gate 3's own units ran on the
pre-T08 pin `f3cca254…` for the whole gate (`driver_staleness_detected`, `halted: false`,
after each of T08–T11), so this close is the first run that can show the fix live. Read three
times during this attempt:

| read at (UTC) | `elapsed_seconds` | `halt_at` | `eta` (mid / lo / hi s, `to`, `samples`) |
| --- | --- | --- | --- |
| 23:28:39 | 0.007 | `{gate: 3, kind: done, unit: null, units_left: 1, arms_next: null, needs_person: false}` | 2147.2 / 1202.4 / 3134.9, `done`, 15 |
| 23:30:30 | ≈ 120 | same | 2027.5 / 1135.4 / 2960.2, `done`, 15 |
| 23:35:30 | 420.2 | same | 1727.0 / 967.1 / 2521.4, `done`, 15 |

Every read had `phase: agent`, `activity: close`, `wu_id` this unit, and this unit
`in_progress` in `plan`. `halt_at` is **not `blocked`**: gate 2's close read
`{kind: blocked, unit: <the close>, units_left: 0, needs_person: true}` and `eta: null` at the
same point. `units_left: 1` counts the running close, as DoD clause 1 and the doc say. `kind`
is `done`, not `gate_end`, because gate 3 is the terminal gate (`_halt_view` maps a terminal
`gate_end` to `done` with `needs_person: false`, a gate 2 rule). `eta` is non-null and counts
down at wall-clock rate (420 s of elapsed time took 420.2 s off `mid`). Its accuracy against the
outcome cannot be read inside the attempt it estimates: the actual is this attempt's
`duration_seconds` in `events.jsonl` when the driver ends it, to be set beside 2147 s
(range 1202–3135). Note for a reader: the ETA's `to: done` counts units only, not the terminal
judge session the driver runs after a close.

### Definition of done, clause by clause

| clause | proven by | result |
| --- | --- | --- |
| 1. `halt_at` right while a unit runs; fails before T08; fix inside `next_stop`; pins unedited | `TestHaltAtDuringAttempt` (in-session samples); its failure on the pre-T08 `next_stop`, re-run here; the `stop_rules.py` diff (one constant and a 13-line block inside `next_stop`; `ready_units`, `blocked_stop`, `pre_dispatch_stop`, `DISPATCHABLE` untouched); `grep "stop_rules.next_stop" specfuse/loop/loop.py` empty, so the driver does not call it; pins byte-identical; the live reading above | proven, in tests and live |
| 2. `escalation.event_command`: six events through the real driver, `SPECFUSE_*` from `halt_at`, `progress_events` decides nothing, never fails or slows a run | `TestEventCommand` (6), `tests.test_progress_events`, `test_agent_policy_schema`; `progress_events.py` imports no `stop_rules` (AST scan + control); it writes neither `events.jsonl` nor STATUS.json | proven in tests. Not observed against a real command on a real run: this repo's policy sets no `event_command` |
| 3. `--watch --json` | `TestWatchJson` (5), incl. the live run and the beat/positive-control pair; text `TestWatch` unedited and green | proven |
| 4. Herdr without a TTY: doc, hint, no relaunch; H1/H2 by the operator or listed | `TestHerdrWithoutTty` (4); the doc section; `herdr.py` diff (hint only in the `OSError` path of `report`, TTY path writes as before); `loop.py` diff has no relaunch | proven for what a test can see; **H1 and H2 not verified** (below) |
| 5. Report only; no key or field added, renamed or re-meant except `units_left`; existing tests unchanged except named edits | the two questions below; `TestReportOnly` + `tests.test_progress_events.TestReportOnly`; the clean broad run | proven; edits named below |

### Herdr: how handoff item 7 shipped, and checks H1 and H2

Handoff item 7 (Herdr state when the driver has no TTY) shipped as **a documented `hc run`
command, not a relaunch**: `docs/concepts/running-under-herdr.md` gives
`hc run --bg --name <feature-id> -- specfuse run --feature <feature-id> --hold`, explains
`--bg`, `--hold`, `--rm` and `--outlive-parent`, and the three ways to read the outcome without
the run's return code. T11's reason, stated in the doc and `GATE-03.md` (PLAN decision 3, report
only): a driver that relaunched itself under `hc run` would change what `specfuse run` returns
to its caller (`--bg` hands back `hc`'s exit code, not the run's). The driver's only change is
one stderr line, once per process, when `HC_TERMINAL_ID` is set and `/dev/tty` cannot be opened.

- **H1 — roll-up** (does the parent tab's dot and space show `blocked`, or only the
  sub-terminal?): **not verified.** No observation is recorded by anyone in the feature folder,
  `PROGRESS.md`, the unit reports or this unit's front matter; `PROGRESS.md` noted the operator
  should run H1/H2 "before or at G3-CLOSE". This close runs headless and cannot observe a
  Herdr tab.
- **H2 — after exit** (with `--hold`, does the sub-terminal keep `blocked` and does the parent
  get the notification; without `--hold`/`--rm`, what shows?): **not verified**, for the same
  reason.

### Did any pinned decision change?

Answer: **no.** `tests/test_halt_decisions_pinned.py` SHA-256 is
`b8f53d7c2d83fcc87e11e074c97e2b0e14a319e76e34a84ed4865735462c1db9` now (`shasum -a 256`, this
session), the value T08 recorded before and after its edit, and the value gate 2's close
recorded. No gate 3 attempt's `files_touched` contains it. Its mtime is 01:25:22 UTC, two
seconds before gate 3's run pinned its build and before T08 started (01:25:25); the content is
unchanged, so that write rewrote identical bytes. All 18 pins pass on this tree. The one
`stop_rules` change (T08) is inside `next_stop`, which the driver does not call; the functions
the driver decides with are byte-identical in the pin diff. The escalation trigger does not
fire.

### Did any existing STATUS.json key or event payload field change name or meaning?

Read from the pin diff `f3cca254 → c3bdd14d`, not from the units' reports.

STATUS.json: **one documented meaning change, as DoD clause 5 allows.** `halt_at.units_left`
now counts a unit that is `in_progress` (T08), and while a unit runs `halt_at` no longer reads
`blocked` for it; `docs/status-file.md` states this. No key is added, removed or renamed:
`progress.py`'s diff has three removed lines, each widened in place (`global _run` gains
`_ended`, `global _stop, _identity` gains `_ended`, `watch()` gains `json_lines=False`); every
other change is added code (event plumbing, the JSON watcher). No line that sets a STATUS.json
key changed. `--watch --json` prints the file as read and writes nothing.

Event payloads: **none changed.** `loop.py`'s diff adds four `_progress.report_event(...)`
calls (after `set_wu` writes a blocked status, after `flush_events` sees a `human_escalation`,
after `task_completed` is flushed, after `set_gate(..., "awaiting_review")`), the `--json` flag
and its argument check, and the `json_lines` pass-through. None builds, renames or adds an
`events.jsonl` payload field, and `progress_events.py` writes nothing to `events.jsonl`
(its docstring, and its code has no file write). `agent_policy.py` adds `event_command` to
the known `escalation` keys and folds the `notify_command` string check into a loop over
`notify_command` and `event_command`: same message text for `notify_command`. `arm_eval.py` adds one `NON_JUDGE_MODULES` entry. `herdr.py`
adds the hint; the TTY path writes the same bytes (`test_working_tty_no_hint_and_bytes_unchanged`).

Verdict paths: **none reads what this feature writes.** The only importer of `progress_events` is
`progress.py`; `TestReportOnly` (gate 1's `VERDICT_MODULES`, incl. `stop_rules`) and
`tests.test_progress_events.TestReportOnly` (the same list, against `progress_events`) are
green; `grep` finds STATUS.json read only in `progress.py`, `progress_events.py` and `eta.py`,
none a verdict module. The second escalation trigger does not fire.

Existing tests edited in gate 3 (clause 5 asks each to be named), from `files_touched`:

- `tests/test_stop_rules.py`: `TestNextStopWithRunningUnits` added (T08); no existing test
  edited per T08's report.
- `tests/test_agent_policy_schema.py`: two `event_command` tests added (T09).
- `tests/test_parallel_dispatch_oracle.py` `TestObservable.test_clause` (T12): the fixed
  bounds `sum_session_seconds ≈ 6.0 ± 10%` and `wall_seconds < sum_session_seconds` became
  `sum_session_seconds` within 10% of the sessions' own measured durations, each ≥ 2 s, and
  `_SESSION_SECONDS ≤ wall_seconds < sum_session_seconds + overhead`, where `overhead` is the
  wrapped `refresh_outlook` + `progress_events.emit` time of the whole run (an upper bound of the
  batch window's). What each proves is kept (sessions ran at once; the wall clock covers them),
  and the barrier still makes a serial batch fail.
- `tests/test_status_contract.py` `TestDocumentedKeys`: four tests added (T12); T09's report
  says it left the file unedited, and `files_touched` agrees (only T12 touched it).
- New in this gate: `tests/test_progress_push_contract.py`, `tests/test_progress_events.py`.
- Not edited: `tests/test_halt_decisions_pinned.py`, `tests/test_run_progress.py`,
  `tests/test_notify.py`, `tests/test_herdr.py`, `tests/test_agent_policy_key_ownership.py`.

### T12's rule: which branch, and the numbers

Branch taken: **< 0.3 s** (the flake is the machine's load, not this feature), so T12 rescaled the
bounds instead of blocking. T12's own numbers (docstring; its result block has no table): five
runs at load ≈ 10, 0.014 s of wrapped bookkeeping inside the batch window, 0.012 s of it after
the last session ended. Re-measured here (`/tmp/claude/g3m/measure_t12.py`, five runs of the
real `test_clause` with its own wrapper read out; `overhead` is the whole run's wrapped time, so
it bounds the batch window's from above):

| run | load (1 min) | `wall_seconds` | `sum_session_seconds` | wrapped `refresh_outlook` + `emit` (s) | passed |
| --- | --- | --- | --- | --- | --- |
| 1 | 6.2 | 2.725 | 6.055 | 0.019 | yes |
| 2 | 6.2 | 2.759 | 6.052 | 0.017 | yes |
| 3 | 5.9 | 2.724 | 6.057 | 0.016 | yes |
| 4 | 5.9 | 2.768 | 6.058 | 0.017 | yes |
| 5 | 5.9 | 2.898 | 6.083 | 0.018 | yes |

Mean 0.0174 s, seventeen times under the 0.3 s line. Gate 2's 0.18–0.31 s per
`progress_outlook_inputs` call was measured at load 60–80 on this feature's real folder; in the
three-unit fixture the refresh is cheap, so gate 2's Finding 5 is the machine, as T12 concluded.

### ETA backtest, re-measured

`python3 scripts/eta_backtest.py`, exit 0, this session, beside gate 2's close:

| measure | gate 2 close (12-24 23:18) | this close (12-25 23:30) |
| --- | --- | --- |
| interval points | 618 | 625 |
| median actual/estimate | 0.88 | 0.89 |
| 25th percentile | 0.56 | 0.57 |
| 75th percentile | 1.45 | 1.42 |
| coverage of adopted `[0.56, 1.46]` | 50% | 51% |
| `wall_seconds` section | insufficient (n=3) | insufficient (n=10) |

The adopted range still covers half the points. `wall_seconds` has 10 points against the 30
the decision needs: open question 1 stays on the PLAN post-merge checklist.

### Consumer-visible contract changes

Each is a `changelog.d/` fragment tracing to `FEAT-LOOP-2026-0262`, written with
`python3 -m specfuse.loop.changelog_fragments add` (`check` exit 0). What a coordinator can now
rely on from gate 3:

- **Added: `escalation.event_command`** — the six events, run as an argument list with the
  `SPECFUSE_*` environment, where-it-stops copied from `halt_at`, `SPECFUSE_STOP_REASON` on
  `stop`; off unless set; never changes a run; coalescing and never-dropped events.
- **Added: `specfuse-loop --watch --json`** — one JSON line per status change, exit codes,
  no line per beat; text `--watch` unchanged.
- **Added: the Herdr no-TTY hint and the documented `hc run` command**, with H1/H2 stated as
  not yet verified.
- **`halt_at` during an attempt:** gate 2's `halt_at` fragment said "Known issue on this branch:
  while a unit's attempt runs, `halt_at` reads `blocked`". The defect never reaches a release, so
  that sentence was corrected in place to state the shipped behaviour (the running unit counts
  in `units_left` and as passing) rather than adding a `fixed` entry for an unreleased defect.

No removals or renames.

### Open questions from `GATE-03.md`

1. **`wall_seconds` feeding the ETA** — n=10, still under 30; stays on the post-merge checklist.
2. **"This run's stop" or "the next person's turn"** — unchanged; gate 3 added no cross-gate
   field. The hub's call.
3. **Unforeseeable stops** — answered by T09: `stop` carries `SPECFUSE_STOP_REASON`
   (`TestEventCommand`: `awaiting_review` and `halted` observed).
4. **Doc reverse direction for gate 1's keys** — answered by T12 (`TestDocumentedKeys`).
5. **`TestObservable.test_clause` load-flaky** — answered by T12: < 0.3 s branch, bounds
   rescaled; ten consecutive passes here.
6. **`eta` accuracy on a real run** — partly: live and counting down in this close; the
   outcome is this attempt's duration, known only after it ends.
7. **H1 and H2** — not verified (above). If H1 fails, the hub decides on a relaunch or a Herdr
   change.
8. **The policy key's spelling** — settled at arming: `escalation.event_command`.

### Findings

1. **The terminal judge and `specfuse lint --closing` read the first "Measurements" heading in a
   multi-gate `RETROSPECTIVE.md`, which is gate 1's.** `judge.build_bundle` and
   `lint_closing.check_feature_oracle_verdict_recorded` both call
   `slice_wu_section(text, "Measurements")`, which returns the first match. With the
   per-gate `### Measurements` headings every close of this feature wrote, the slice was gate 1's
   section, and at `###` level it also stops at the next `###` heading, so even gate 1's own
   `### feature_oracle: PASS` line fell outside it. This close's first lint run failed `close-n`
   for that reason with the gate 3 verdict line present. Worked around here by renaming gates 1
   and 2's headings and writing gate 3's as `## Measurements` with no line inside it starting with
   `**` (the slice also ends there). The durable fix is in `specfuse/` (slice the closing gate's
   section, or the last match), which this unit may not touch; for the operator to file.

### Deferred verification

Every acceptance criterion in `GATE-03-CRITERIA.md` (19) was verified in-loop this session. What
was not verified in-loop:

1. **H1 (Herdr roll-up)** — DoD clause 4's operator check; needs a person in a Herdr tab.
2. **H2 (Herdr after exit)** — same.

### What the loop did NOT verify

1. **H1 and H2.** Reason: they need a person in Herdr; no observation was recorded. Where it gets
   checked: the operator, in Herdr, per the doc's "Two checks are unverified" list.
2. **T12#1's "the result block's `notes` carries the measurement table" half.** Reason: T12's
   result block is `status: complete` with a one-line summary and no `notes`; the five-run
   table exists nowhere from T12. The substance was re-measured here (table above), and the
   branch matches. Where it gets checked: nowhere further. Second gate in a row a "`notes`
   says …" criterion went unreported (gate 2: T04); see the lesson.
3. **`event_command` against a real command on a real run.** Reason: this repository's agent
   policy sets no `event_command`, so this close's run sends nothing; proof is through stub
   sessions and a recording script. Where it gets checked: the first coordinator that sets it.
4. **`eta` against this attempt's outcome.** Reason: the actual is written when the attempt ends.
   Where it gets checked: this close's `attempt_outcome.duration_seconds` against 2147 s
   (1202–3135).
5. **T11's first attempt's 1712 s.** Reason: it ended `produces_not_in_diff` at $0.39 after 28.5
   minutes of session time, and the attempt's result block was not kept; why the session ran so
   long (a hung test is plausible) is unknown. Where it gets checked: not planned.

## Cost analysis

Gate 3's own section. Reconciled from `events.jsonl` `attempt_outcome` events against each
unit's `planned_cost_usd`. Gate 3's units plan **22.00** (T08–T12 17.00, this close 5.00);
`GATE-03.md` sets `cost_budget_usd: 27.00`; `PLAN.md` plans **70.00** for the feature (raised
at gate 3's arming).

| unit | planned (USD) | actual (USD) | attempts (outcomes) | duration (s) | model |
| --- | --- | --- | --- | --- | --- |
| T08 | 4.00 | 1.0076 | 1 (passed) | 293.6 | opus / high |
| T09 | 5.00 | 3.4822 | 1 (passed) | 867.7 | opus / high |
| T10 | 3.00 | 0.5591 | 2 (`produces_not_in_diff` 0.4186, passed 0.1406) | 496.0 | sonnet / medium |
| T11 | 2.50 | 0.5254 | 2 (`produces_not_in_diff` 0.3922, passed 0.1332) | 1835.6 | sonnet / medium |
| T12 | 2.50 | 0.5174 | 1 (passed) | 1216.2 | sonnet / medium |
| T08–T12 | 17.00 | **6.0918** | 7 recorded | 4709.1 | |
| G3-CLOSE (this attempt) | 5.00 | not yet recorded | 1 | — | opus / high |

The seven recorded attempts spent $6.09: 35.8% of the $17.00 planned for them, 22.6% of
`cost_budget_usd`. Every `task_completed.cumulative_cost_usd` equals the sum of that unit's
`attempt_outcome` costs (no re-arm reset this gate, unlike T03 and T04). T09 was the gate's
largest unit by plan and by spend (57% of the units' cost).

**Gate 2, settled.** G2-CLOSE-INTERMEDIATE $4.9866 (2448.6 s; planned 4.50, a 10.8% overrun)
and G2-PLAN $3.7586 (711.6 s; planned 6.00). Gate 2's total is **$14.4110** against its planned
$25.00. With gate 1's $6.9417, the feature has recorded **$27.4446** of $70.00 (39.2%) before
this close's attempt.

**Not in `events.jsonl`.** The broad run and the judge-editing evaluation are the driver's, with
no model session. The operator's arming (between G2-PLAN at 23:55:16 and the run at 01:25:24) and
the judge-editing acknowledgement were made outside the driver; their cost is unrecorded.

**Where the wall clock went.** Gate 3's run pinned its build at 01:25:24 and finished its broad
run at 03:00:23: 1 h 34 m 59 s (5,699 s). Unit attempts: 4,709 s (82.6%), of which T11's failed
first attempt alone was 1,712 s (30.0% of the gate). Broad run: 985.5 s (17.3%). No baseline
probe, no failed broad run. Then the expected `judge_editing_terminal` stop: 03:00:24 to this
close's dispatch at 23:28:30, about 20 h 28 m waiting on a person. Compared with gate 2 (broad
runs and a probe 61% of the wall clock), gate 3's time went to the units.

### Failure-class breakdown

| class | unit / event | count | cost (USD) | what it was |
| --- | --- | --- | --- | --- |
| `produces_not_in_diff` | T10 attempt 1 | 1 | 0.4186 | `tests/test_run_progress.py` was in `produces:` (to pin the text watcher), but criterion 4 requires its `TestWatch` cases to "pass unedited"; attempt 1 rightly did not touch it. Attempt 2 dropped it from `produces:` with a reason ($0.14) |
| `produces_not_in_diff` | T11 attempt 1 | 1 | 0.3922 | the same contradiction with `tests/test_herdr.py` (criterion 3: "existing tests pass unedited"); 1,712 s of session. Attempt 2 dropped it ($0.13) |
| `judge_editing_terminal` (expected) | gate 3 end, 03:00:24 | 1 | $0.00 | planned (`GATE-03.md`, PLAN decision 7); acknowledged by the operator |

The two refusals are one cause: a plan listing in `produces:` a test file its own criteria say
must pass unedited. Gate 2's T07 was refused the same way on the same file
(`tests/test_run_progress.py` in `produces:`, untouched by attempt 1), though there the second
attempt did add tests. Lesson promoted.

## Lessons promoted (gate 3)

Two rules went to `.specfuse/LEARNINGS.md` under `FEAT-LOOP-2026-0262/G3-CLOSE`: a test file a
unit's criteria require to pass unedited goes in `runs_tests:`, never `produces:` (two
`produces_not_in_diff` refusals in this gate, a third on the same file in gate 2); and a criterion whose evidence is "the result
block's `notes` says …" is checked by no guard and went unreported in two gates, so durable
evidence goes in an artifact the unit produces. A third observation, that a gate fixing what the
driver reports shows the fix live only on the next pinned run (this close), is recorded here but
not promoted: the driver already says so (`driver_staleness_detected`).

## Retrospective (gate 3)

**What went well.** The gate fixed what gate 2's close found, first and in the right place: one
13-line block inside `next_stop`, which the driver never calls, with the 18 pins byte-identical and
a test that fails on the old function, re-proved here. This close's own STATUS.json is the
evidence: `halt_at` names the real stop and `eta` counts down, where gate 2's close read `blocked`
and `null`. The walking-skeleton oracle worked as designed (three skips, three owners, none left),
the broad run passed first time, and the units spent $6.09 of $17.00. T12 settled a two-gate-old
flake with a measurement instead of a looser bound by guess.

**What did not.** Two of seven attempts were refused for the same plan contradiction gate 2
already hit once, and one of them burned 28 minutes. T12's criterion asked for a table in `notes`
and got a one-line summary, which no guard noticed. The Herdr checks H1 and H2, the only way to
know whether the documented `hc run` actually gives the parent tab the blocked state, are still
unrun, so handoff item 7 ships as documentation whose key premise is unverified.
