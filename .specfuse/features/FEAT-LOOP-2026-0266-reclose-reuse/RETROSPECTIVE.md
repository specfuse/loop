<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0266, a driver-run `tier: close` suite, and re-closes that reuse it and the broad run

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Every clause in `GATE-01.md` has a test class that asserts it,
no `unittest.skip` survives in the six gate modules, and no probe or reading showed the unmodified code
contradicting a clause. 29 mutation probes left ten survivors. Seven of the ten (9, 13, 24, 25, 26, 28,
29) are proof gaps with correct code on a clause, recorded in `FOLLOW-UPS.md` as follow-ups under the
`GATE-01.md` rule ("How a mutation probe counts"); one (12) is a decision-24 label, not a clause, and is
recorded with them; two (22, 23) do not touch a clause. Two readings could move the verdict and are laid out so a
reader can rule differently: clause 7's `docs/status-file.md` sentence is pinned by no test (probe 24),
and clause 6's "the judge's bundle carries the same facts" is asserted at the bundle but not at the
call that fills it (probe 28). For both, the unmodified code and text were read and run and do what the
clause says, which is why they are proof gaps and not "a clause with no test class".

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
scripts lived under `$TMPDIR`; no source or test file in the checkout was edited. This session ran no
git command that writes. The working tree differs from the last commit only by this close's own files
(this folder's bookkeeping and `changelog.d/FEAT-LOOP-2026-0266-a-code-gate-in-specfuse-verification-yml.md`).
The tests ran outside the sandbox, which the integration fixtures need.

carried forward: 0 criteria, re-measured: 20

`GATE-01-CRITERIA.md` carries twenty criteria (T01#1 to T06#3), all `unverified` when the close began and
none carried from an earlier attempt (the worklist in the unit prompt says the same). The "red first"
criteria ask that a test fail on the tree before the unit; this session did not run that tree, so those
stay `unverified`. The rest are covered by the runs below.

### This close's own broad run: reused, not fresh

`events.jsonl` ends the history of the gate's broad run with one `broad_run_reused` (2026-12-30T00:25:13Z),
not a `broad_run_result`. It names the record (`ran_at` 2026-12-29T16:53:48Z, `ok: true`, 1913.1 seconds)
and the result event it stands for (`reused_event`: `broad_run_result`, 2026-12-29T16:53:48.54Z). The
gate file's `broad_run:` block carries `ok: true` and `failing: []`, and the driver's note for this
close says the same: "Broad run ... reused ... ok: true". The gate had four broad runs in all, three red
and one green, 9794.9 seconds of suite time (2770.8, 2763.2, 2347.7 red; 1913.1 green). Between the green
run and this close the tree changed only under `.specfuse/` (the build pin, the operator's
`judge_edit_acknowledged` after the `judge_editing_terminal` halt, 7.5 hours later), so the key did not
move and the 1913.1-second run was not repeated. It is the first reuse of a green broad run this feature's plan
can point to (PLAN.md: "no green broad run was ever repeated at an identical key"); I did not search other
features' logs. I did not re-run the broad set (not run by this session: the full
suite, coverage, the bats suites and every `tier: broad` gate).

This repository declares no `tier: close` gate, so there is no `close_suite:` record and no
`close_suite_*` event in this gate (the driver's note: "Close suite: none declared"). This close cannot
itself show the saving on a close suite (decision 27); the rows below measure the wiring on fixtures.

### Prediction for the first consumer re-close after a bookkeeping-only change

On a consumer with its functional suite in a `tier: close` gate, a re-close after a change that touches
only `.specfuse/` and the changelog path of its `changelog.mode` (`CHANGELOG.md` in `single`,
`changelog.d/` in `fragments`) will emit one `close_suite_reused` and one `broad_run_reused`, no
`close_suite_result` and no `broad_run_result`; the gate file's `close_suite:` block and `broad_run:`
block keep their `ran_at`; the close unit's own prompt carries `## Driver verification at this tree`
naming the close suite as `reused`; and the close spends zero seconds on the suite (the 3756 s and
2263 s the close agent spent on two closes in #3840). It is falsified by any `close_suite_result` after a
bookkeeping-only commit, by a `close_suite_reused` whose `reused_event` is `null` on a log written after
this feature, or by suite time in the close session. A stray committed file (a suite-output file, say)
will move the key and falsify it for that reason (decision 15, below). A re-close after a code commit
will emit one `close_suite_result` (`ReCloseTest`).

### feature_oracle: PASS

`python3 -m unittest tests.test_close_suite_oracle -v -b`: exit 0, `Ran 8 tests`, `OK`, no skips
(`CloseSuiteEndToEndTest` 2, `TierResolutionTest` 4, `ReCloseTest` 1, `ChangelogOnlyReCloseTest` 1).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_close_suite_oracle tests.test_close_suite_events tests.test_close_suite_told tests.test_close_suite_docs tests.test_reuse_tree_key tests.test_gate_tier_values -b` | exit 0, `Ran 39 tests`, `OK` |
| `python3 -m unittest tests.test_driver_event_registry_covers_emitters tests.test_scaffold_data_in_sync tests.test_skills_vendored_in_sync tests.test_baseline_persistence tests.test_red_baseline_never_reused -b` (the registry, the byte-identical copies and the two modules that pin `_current_tree_hash`) | exit 0, `Ran 36 tests`, `OK` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|self.skipTest\|@skip\|expectedFailure"` over `tests/test_close_suite_*.py`, `tests/test_reuse_tree_key.py`, `tests/test_gate_tier_values.py` | no match (exit 1); six modules, 39 tests |
| `grep -n "tier:" .specfuse/verification.yml .specfuse/verification.yml.example specfuse/loop/data/verification.yml.example` (the arming probe in `GATE-01.md`) | the gates in this repository's `verification.yml` and both examples declare only `tier: broad`; `tier: close` appears in the examples' comment block (lines 99 to 118) only. No unknown value, so the new configuration error fires on nothing here |
| a `needs:` gate in a `tier: close` gate on a set where the dependency is not in the close set, through `run_gate_close_set` | `(False, ...)` with one synthetic `configuration` entry: "gate 'functional' declares `needs: [tests]` but no 'tests' gate is configured in this set" (decision 10; no test asserts it, see the table) |
| `loop._verification_record_lines` and `judge.render_judge_prompt` on this feature | the record line names the broad run and "Close suite: none declared"; the judge prompt carries `## The driver's verification runs` |
| `python3 -m specfuse.loop.changelog_fragments check` after the entry below | exit 0 |

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, where a `tier: close` gate runs | `TierResolutionTest` (`test_close_returns_only_close_gates`, `test_narrow_and_broad_never_return_a_close_gate`, `test_gate_tiers_constant`, `test_probe_baseline_does_not_run_a_close_gate`); `GateTierValuesTest` (`test_unknown_tier_is_a_configuration_error` over `"closed"`, `3`, `None`, `["close"]`: the message names the gate and `narrow, broad, close`; `test_known_tiers_and_no_key_are_accepted`; `test_shipped_verification_files_pass_unchanged` for `.specfuse/verification.yml` and the packaged example) | yes. `resolve_gate_tiers(.., "close")` returns exactly the close gates, `narrow` and `broad` never return one, and `probe_baseline` runs none (probes 1, 2, 3, 4b, 15 caught). A `verification.yml` of only `tier: broad` resolves as before. Gap: the `needs:` configuration error in the close set (decision 10) has no test |
| 2, once per tree, before the terminal close | `CloseSuiteEndToEndTest.test_first_terminal_close_runs_close_suite_once` (the counter gate ran exactly once through `loop.run`, so not per attempt and not in the broad run; one `close_suite_result`, `ok: true`; a `close_suite:` block with `tree` and `ran_at`); `test_fixture_with_no_close_gate_gets_no_block_and_no_event`; `ReCloseTest`; `RedCloseSuiteTest` (the close unit is neither dispatched nor charged) | yes, with gaps. Probes 1, 2 and 18 caught. Gaps: no test asserts the close suite is not run before a `close-intermediate` (probe 9 survives, the "no" row of the table); the oracle asserts `tree` and `ran_at` of the record, not `duration_seconds` (probe 25); the phase label `close` on the per-gate events (probe 12) and the `close_suite` activity at the seat (probe 13) are asserted by no test. I read the seat: `pre_close_verification` returns before the close suite when `wu.type != "close"` |
| 3, reuse key | `ReuseTreeKeyTest` (`test_changelog_only_change_keeps_the_key`, `test_fragment_only_change_keeps_the_key_in_fragments_mode`, `test_a_src_commit_changes_the_key_in_both_modes`, `test_specfuse_only_change_keeps_the_key`, `test_written_paths_are_top_level_names_in_both_modes`); `GateSetKeyTest` (`test_changing_the_close_gate_command_reruns_the_close_suite`, `test_a_broad_run_record_without_gate_set_is_rerun`, `test_digest_moves_with_name_command_and_order`); `ChangelogOnlyReCloseTest`; `ReCloseTest`; `RedCloseSuiteTest` (a red record is re-run after the fix) | yes. The key ignores `.specfuse/` and the paths `written_paths` returns for the mode, and moves on any other change; both records need the gate-set digest to match, and a record without one is re-run; a red record is never reused (probes 5, 6, 7, 8, 19 caught). `_current_tree_hash` still moves on a changelog commit (`assertNotEqual` in the first two tests), and the modules that pin it ran green. `_working_tree_key` (driver-oracle trust check) is read, not re-tested: it was not edited and no module of this gate asserts it |
| 4, reuse events | `ReuseEventTest` (`test_close_suite_reuse_names_the_result_it_reuses`, `test_broad_run_reuse_names_the_result_it_reuses`, `test_reuse_with_no_result_event_names_null`); `ReCloseTest` (one `close_suite_reused`, none on the real runs); `tests.test_driver_event_registry_covers_emitters` | yes. The skip carries `gate`, `tree`, `gate_set`, `ran_at` and `reused_event` (`{event_type, timestamp}` or `null`); the real run emits only the result event; the three types are registered (probes 10, 16, 17, 18, 27 caught) |
| 5, a red close suite halts | `RedCloseSuiteTest.test_failing_close_gate_halts_before_the_close` (`awaiting_review`, close attempts unchanged and no `attempt_outcome` for it, one `human_escalation` with `reason: close_suite_gate_failure`, the six `escalation._PART_HEADINGS` in the message, the next call re-runs the gate); `FormatCloseSuiteFailureTest` | yes, with gaps. Probes 8 and 11 caught. Gaps: the `could_not_run` path for a gate the environment refused (probe 26) and the printed copy of the message (probe 29) are asserted by no test. I read both: the seat sends a `could_not_run` entry to `format_could_not_run_brief` as the broad run does, and prints the message before returning 1 |
| 6, the close and the judge are told | `ClosePromptSectionTest` (five tests: both records named, fresh or reused, `ran_at`, `ok: true`, "Do not re-run" and `## Measurements`; the `light` profile gets it too; another tree "does not cover this tree"; "none declared"; `close-intermediate` and an implementation unit get none); `JudgeBundleTest` (section present when records are passed, prompt byte-identical to the plain render when `None`, adds no numbered rule); `MissingGateFileTest` | yes, with a gap. Probes 10, 14, 20 caught. Gap: the driver's call that fills the judge bundle (`verification_runs=` in `loop.py`) is asserted by no test; dropping it survives (probe 28). I ran `_verification_record_lines` and `render_judge_prompt` on this feature and the section is there |
| 7, docs, rules and the session's tier | `CloseSuiteDocsTest` (`test_every_tier_broad_surface_names_tier_close` over the six canonical files, `test_example_describes_the_close_suite`, `test_close_discipline_names_driver_record_and_current_key`, `test_copies_are_byte_identical`); `PreambleTest.test_preamble_forbids_running_close_tier` (in `tests/test_gate_tier_values.py`); `CloseSuiteActivityTest.test_close_suite_is_a_known_activity` | yes, with a gap. The needles are present and every packaged copy is byte-identical (also `tests.test_scaffold_data_in_sync` and `tests.test_skills_vendored_in_sync`, green). Gap: nothing asserts that `docs/status-file.md` names the `close_suite` activity (probe 24 survives; the sentence is in both copies, which `diff` shows identical). The "a session never runs a `tier: close` gate" sentence is pinned by the word `tier: close`, not by what it says |

No `unittest.skip`, `skipIf`, `skipUnless`, `skipTest` or `expectedFailure` survives in
`tests/test_close_suite_*.py`, `tests/test_reuse_tree_key.py` or `tests/test_gate_tier_values.py`.

### Flag-scope table: the test that asserts each row

| Code path | Runs a `tier: close` gate? | Test that asserts it |
|---|---|---|
| `verify()` per-attempt (`resolve_gate_tiers(.., "narrow")`), `show_narrow` | no | `TierResolutionTest.test_narrow_and_broad_never_return_a_close_gate` (the filter both call), and `CloseSuiteEndToEndTest.test_first_terminal_close_runs_close_suite_once` (the counter is 1 across every per-attempt verify, the broad run and the close). No test calls `show_narrow` with a close gate; probes 22 and 23 (the two call sites asking for the broad tier) survive, and they do not touch the clause, since the broad tier drops `tier: close` too |
| `run_gate_broad_set` (`resolve_gate_tiers(.., "broad")`) | no | `TierResolutionTest.test_narrow_and_broad_never_return_a_close_gate`; the end-to-end counter |
| `probe_baseline` | no | `TierResolutionTest.test_probe_baseline_does_not_run_a_close_gate` (probe 4b caught) |
| close set before the terminal close (`pre_close_verification`) | yes, once per key | `CloseSuiteEndToEndTest`, `ReCloseTest`, `ChangelogOnlyReCloseTest`, `ReuseEventTest`, `RedCloseSuiteTest` |
| seat before a `close-intermediate` | no | **no test.** Probe 9 survives; follow-up 1 |
| `gate_commands.iter_code_gates` (CI, `scripts/smoke-test.sh`) | yes, unchanged | `tests.test_ci_runs_every_gate` and `tests.test_gate_commands_needs` pin the iterator; neither declares a `tier: close` gate, and this feature edited no line of `gate_commands.py`. Read, not asserted for a close gate |
| `gate_cache_key` per-gate PASS cache | not reached | none; per-attempt only, and the end-to-end counter shows a close gate never reaches a per-attempt run |

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, `tests/`, `plugins/`, `docs/`, `scripts/`,
`.specfuse/` less the features), then the six modules (39 tests); the docs probe also ran the status,
scaffold-sync and skills-sync modules. The unmodified copy was green first. Two defects of my own are
disclosed: probe 4's first form replaced the `broad` filter at both its sites and so failed for the wrong
reason (replaced by 4b, which changes only `probe_baseline`); and the first pass over probes 5 to 21
reported every one caught because probe 4 had left a counter file in the shared temporary directory that
`test_probe_baseline_does_not_run_a_close_gate` reads (follow-up 5). I deleted it, re-ran 1 to 21, and
the table is that second pass. Probes 22 to 29 were run after it, one batch each.

29 probes: 19 caught, 10 survive (9, 12, 13, 22, 23, 24, 25, 26, 28, 29).

| Clause | Substitution | Result |
|---|---|---|
| 1 | the narrow tier returns close gates (1); the broad tier returns them (2); the close tier returns every gate (3); `probe_baseline` keeps close gates (4b); an unknown `tier` accepted (15) | caught, all five |
| 1 | `show_narrow`'s call site (22) and `verify()`'s (23) ask for the broad tier | survive; not claimed: both tiers drop `tier: close`, and the two differ only for a `tier: broad` gate, a property older than this feature |
| 2 | close suite also runs before a `close-intermediate` (9) | **survives (gap, follow-up 1)** |
| 2 | `close_suite:` block drops `duration_seconds` (25) | **survives (gap, follow-up 1)** |
| 2 | per-gate events of the close suite labelled `broad` (12); activity at the seat labelled `broad_run` (13) | **survive (gap, follow-up 4)** |
| 3 | key keeps the changelog path (5); close reuse ignores the gate set (6); broad reuse ignores it (7); close reuse accepts a red record (8); `written_paths` ignores the mode (19) | caught, all five |
| 4 | `reused_event` always null (10); reuse event omits `ran_at` (16); `broad_run_reused` never emitted (17); `close_suite_reused` never emitted (18); `close_suite_reused` also on a real run (27) | caught, all five |
| 5 | halt reason renamed (11) | caught |
| 5 | `could_not_run` path for the close suite sends the generic reason (26); the halt prints nothing (29) | **survive (gap, follow-up 2)** |
| 6 | prompt section also for `close-intermediate` (14); judge section rendered with no records (20) | caught, both |
| 6 | the judge bundle is built with `verification_runs=None` (28) | **survives (gap, follow-up 3)** |
| 7 | `close_suite` removed from `progress.ACTIVITIES` (21) | caught |
| 7 | `docs/status-file.md` stops naming `close_suite`, both copies (24) | **survives (gap, follow-up 4)** |

For every survivor but 22 and 23 the unmodified code or text was read against the clause and does what the
clause says. Probes 22 and 23 are not claimed as gaps.

## What the loop did NOT verify

- **A real consumer suite moved to `tier: close`** (`PLAN.md` post-merge checklist, first line). Every
  fixture gate here is a counter script in a temporary repository, and this repository declares no
  `tier: close` gate. No consumer's functional suite ran as a driver-owned close suite, and no consumer
  dropped "run the full suite" from its close unit.
- **A real re-close reusing it** (second line). `ReCloseTest` and `ChangelogOnlyReCloseTest` call
  `pre_close_verification` on a fixture and read a counter. The only real reuse observed is this gate's
  own `broad_run_reused`, and that saved a broad run, not a close suite. The prediction above is
  unobserved; the 56 to 80 minute saving is a claim about a consumer, not a measurement.
- **A real red close suite halting** (third line). `RedCloseSuiteTest` halts a fixture and reads the
  event and the message. No operator read the brief, no `/unblock-wu` or fix-and-resume ran after a real
  `close_suite_gate_failure`, and the `could_not_run` path for a refused close gate was not run at all
  (probe 26).
- **The known limit: a stray committed file still moves the key** (decision 15). The key drops `.specfuse/`
  and the changelog path and nothing else, so a close that commits a suite-output file, a lockfile or a
  coverage report makes the next close re-run the suite. No test asserts this, by design; the key is built
  from top-level entries, so the saving depends on the consumer's close committing nothing else.
- **The cost of excluding the changelog from the key** (decision 14). A green broad run now survives a
  changelog-only commit, so `changelog-fragments`, a broad gate here, is not re-run for that change. The
  close's own entry goes through `changelog_fragments.add` and the close-k check, but a hand-edited
  malformed changelog after a green record escapes the reused run until CI or the next code change. No
  test builds that case.
- **A consumer on `changelog.mode: single` with the real driver.** The key tests cover both modes against
  fixtures; no consumer's `CHANGELOG.md` close ran under the new key.
- **The operator-visible shape of the halt and the new prompt sections.** The six-part brief and
  `## Driver verification at this tree` are asserted by headings and substrings; whether a close agent
  actually cites the record and does not re-run the suite, and whether the judge uses
  `## The driver's verification runs` or reproduces anyway, were not observed. This close is the first
  to receive the section ("Close suite: none declared") and it carried one broad record, which I cited.
- **The `needs:` configuration error in the close set** (decision 10). Read and run once by hand above;
  no test.
- **Behaviour on a log from before this feature.** `test_reuse_with_no_result_event_names_null` covers a
  reuse with no result event; no test resumes a real pre-feature gate file with a `broad_run:` block that
  has no `gate_set` (one extra run, in the safe direction, by design).
- The red half of each "red first" criterion (see Measurements).
- The full broad tier in this session (see Measurements): cited, not re-run.

## Consumer-visible contract changes

Added and changed; one changelog entry,
`changelog.d/FEAT-LOOP-2026-0266-a-code-gate-in-specfuse-verification-yml.md`, written with
`python3 -m specfuse.loop.changelog_fragments add`, class `added`, tracing to `FEAT-LOOP-2026-0266` and
citing #3840.

1. `tier: close` on a `code` gate in `.specfuse/verification.yml` (added): the driver runs it once per
   tree, after the broad run and before a terminal `close`, never per attempt, in the broad run, at the
   baseline probe or before a `close-intermediate`.
2. The `close_suite:` block in the gate file (added): `tree`, `gate_set`, `ran_at`, `ok`, `failing`,
   `duration_seconds`. `broad_run:` gains optional `gate_set` and `duration_seconds`.
3. Three driver events (added), registered in `driver-event.schema.json`: `close_suite_result`,
   `broad_run_reused`, `close_suite_reused`. `broad_run_result` gains `gate_set` and its `tree` now carries
   the reuse key.
4. The reuse key for `broad_run:` and `close_suite:` (changed): it ignores `.specfuse/` and the changelog
   path of the project's mode, and a record is reused only when its gate-set digest matches; a record
   written before this feature has none and is re-run once. The baseline record and the changed-file test
   map keep their keys.
5. A red close suite halts the gate (added): `awaiting_review`, `human_escalation` reason
   `close_suite_gate_failure`, a six-part brief, no unit charged; a refused gate takes `could_not_run`.
6. An unknown `tier:` value is a configuration error (changed): a `tier` outside `narrow`, `broad`,
   `close` names the gate and the allowed values. Before, an unknown value ran in both tiers.
7. A terminal `close` prompt carries `## Driver verification at this tree`, and the judge's bundle
   `## The driver's verification runs` (added); with no records the judge prompt is unchanged.
8. The `close_suite` run activity (added) in `progress.ACTIVITIES` and `docs/status-file.md`;
   `SCHEMA_VERSION` is unchanged.
9. `verification.yml.example`, `result-contract.md`, `verification-discipline.md`, `close-discipline.md` §5,
   `WU.template.md`, the dispatch preamble and the `verification` and `derive-verification` skills (changed)
   name `tier: close` where they name `tier: broad`.

**Upgrade effect to read before release.** A `verification.yml` that declares only `tier: broad`, or no
`tier:` at all, behaves as before: no block, no event. A consumer that wrote a `tier:` value other than
`narrow`, `broad` or `close` (a typo that used to run in both tiers) now fails with a configuration error
instead. A gate in flight with a green `broad_run:` block and no `gate_set` re-runs its broad run once.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The six producing units cost $3.0656 against $21.50 planned for them; the feature's plan total is
$26.50 (`planned_cost_usd` in `PLAN.md`: the six units' $21.50 plus this close's $5.00), and the gate's
`cost_budget_usd` is $32.00.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $5.00 | $0.7920 | 1 |
| T02 | $3.50 | $0.5102 | 1 |
| T03 | $4.00 | $0.6547 | 1 |
| T04 | $3.50 | $0.5855 | 1 |
| T05 | $2.50 | $0.2076 | 1 |
| T06 | $3.00 | $0.3156 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the six units | $21.50 | $3.0656 | |

- Spend is 14.3% of the six units' plan, 11.6% of the feature's plan and 9.6% of the gate budget. The plan
  over-allocated; the largest unit, T01 (the walking skeleton), used 15.8% of its $5.00. `task_completed`
  carries the same per-unit figures as `attempt_outcome`.
- Re-dispatch spend: $0. All six units passed on attempt 1; no `replan` event.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be reconciled
  here. This session read the rule, the six test modules and the seat, ran the oracle, the six modules and
  five neighbour modules, and 29 probe runs of the six modules plus one discarded first pass of 21; the
  figure is not measured. `events.jsonl` has 428 events before this close.
- What `events.jsonl` does not price: the four broad runs (9794.9 seconds of suite time, three red) and the
  judge session, which has not run. It has 126 `gate_result` events; none is priced. In time, the broad runs
  dominate: 9794.9 s of suite time against 1532.3 s for all six units' attempts
  (`attempt_outcome.duration_seconds` summed).
- Off-plan signal: the gate carries three `human_escalation` events with `reason: broad_run_gate_failure`
  (09:29, 10:19 and 10:58 local) and one `judge_editing_terminal` halt that the operator acknowledged
  (19:25 local), so this section and the breakdown below are owed on any reading of
  `loop.reflection_required`. The log also carries five `driver_staleness_detected` events; none halted.

### Failure-class breakdown

No work-unit attempt failed: the six `attempt_outcome` events are `passed`, and `summarize_attempt_failure_classes`
has nothing in scope. The failures are the three red broad runs, each failing `tests` and `coverage`
(signatures `(failures=1,`, `#207: surefire failures name Class.method, not 'FAIL: test_*' ... ok` and
`(errors=9,`). From the commit log, not from a reproduction: after the first, a test pinning the close
suite's halt sites landed (946688dc); the second ended in the operator reopening the gate "after a load
timeout on the broad run" (bcab9684); after the third, `fix(loop): a missing gate file means no verification
record, not a crash` landed (d8f3d84d, which `MissingGateFileTest` pins), and the fourth run was green. This
close did not reproduce any of the three failures, so which commit cleared which is the commit messages'
claim.

## Reflection for the next feature

The wiring is pinned where the units' own tests aimed (the tier filter, the key, the reuse and result
events, the halt) and thin at three kinds of seam: a call that only forwards a value (the judge bundle's
`verification_runs=`, the printed brief), a branch that only a different fixture reaches (the
`could_not_run` path, the `close-intermediate` seat) and a sentence in a doc that a needle cannot see
(the status-file activity). None needs a production change. The spend that mattered was not the units': the broad run was red three
times, 7881.7 seconds of suite time (2770.8 + 2763.2 + 2347.7), before the fourth went green and became
the one the close could reuse, which is the saving this feature exists to make for a consumer. The lessons are staged in `LEARNINGS-pending.md`.
