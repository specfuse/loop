# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`not_met` (advisory). This is the fifth close. One criterion has a counterexample: Definition of
done 8 says no prose surface still states that the selection is `produces:` only, and the module
docstring of `tests/test_tiered_verification_e2e.py` still does. #3658 itself is discharged.
`FOLLOW-UPS.md` holds the one open entry.

**Behaviour is not in question.** The `feature_oracle` passes, the driver's broad run is clean,
and no escalation trigger fired. What fails is one stale sentence in a test file that predates
this feature.

**The reading used.** The fourth close counted a Python docstring as a prose surface, and #3658
was repaired on that basis. This close applies the same reading to `tests/`. Excluding test
files would be a new limit, adopted at the moment it decides the result, and the clause does not
state it. Dated records (changelog history, feature folders) are excluded, because they describe
what was true when written. **The case for the other result is real:** the clause sits under
"Documented" and its other sentences name user-facing surfaces; and clause 9 freezes existing
tests, so reading clause 8 to cover their docstrings makes the two clauses pull against each
other. Choosing that limit is the operator's decision.

## Measurements

"Fresh" means run in this fifth close. A line marked with an earlier close is quoted from it and
was not re-run. No git command was typed. Tests and probes ran git inside temporary repositories,
and `tests.test_changed_file_test_selection` reads this checkout's `HEAD`. Probes and copies
carrying older driver builds lived under `$TMPDIR`. This close edited no file under `specfuse/` or
`scripts/`.

carried forward: 41 criteria, re-measured: 5

The five are T10#1 and T11's four. T11's are recorded `pass` in `GATE-01-CRITERIA.md`. T10#1 is
recorded `unverified`; see its row.

### feature_oracle: PASS

Fresh. `python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 41 tests`,
`OK`. `grep -nE "skip(Test|If|Unless)?\b" tests/test_declared_test_selection.py`: no output,
exit 1. `grep -n "cfg=" tests/test_declared_test_selection.py`: no output, exit 1.

### The five re-measured criteria

| Criterion | Check (fresh) | Result |
|---|---|---|
| T10#1 live config comment | read of the comment; `runs_tests:`-only probe; the loader one-liner | the comment names the union, both fallbacks and `--show-narrow`; the runner received `tests.test_a`. **The criterion's `git diff` check that no non-comment line changed was not run** (git barred, and no pinned build holds this file). The loader prints the `narrow_command`, which covers that one line only |
| T11#1 greps | both commands as written | exit 1 and exit 1 |
| T11#2 docstrings | read through `ast.get_docstring` | `verify()` states the union and the fallback and points at `resolve_narrow_selection`; `select_narrow_test_modules` says it is the `produces:` half only and that `resolve_narrow_selection` unions the other sources |
| T11#3 only docstrings changed | the criterion's AST comparison, with the `loop.py` pinned before T11 (tree `403a2db8…`) in place of `git show HEAD:` | `same`. Positive control: with one constant flipped in a copy, `DIFFERENT`. Text `diff` shows changed lines only inside the two docstrings. No other `.py` file in that pin differs |
| T11#4 oracle module | the oracle run above; also inside the 45-test run with `tests.test_scaffold_data_in_sync` | exit 0 and exit 0 |

### Follow-up re-run conditions

Fresh. Exit codes are tabled in `FOLLOW-UPS.md` "Discharged". #3658's condition holds in full.
The probe for #3652 used a quoted path key, an unquoted path key, an unquoted glob key with a
block value, a path key beside `paths:` inside an entry, a flow mapping and a plain-name mapping.
All twelve calls reported a CONFIGURATION ERROR, ran no gate, raised nothing and, from
`verify()`, showed the list shape. The probe exited 0. The "Known limit" count is 0 in all seven
fragments. `python3 -m specfuse.loop.changelog_fragments check`: exit 0.

### Clause 6: what the parse-failure message names

For the five shapes the parser rejects, the message names `.specfuse/verification.yml`, the line
and the parser's reason, **not the gate**. The plain-name mapping, which loads, also names
`gate 'tests'`. The parser raises before there is a gate object to name. This close reads clause
6's "the gate and the entry" as applying to shape checks on a file that loads. The third close
stated the same reading, and its judge's two findings did not include clause 6.

### Clause 8: prose surfaces

Fresh. Four searches:

1. Every comment block and docstring in `specfuse/**/*.py`, split into sentences, for `produces`
   with a selection word: 6 hits, none states the old rule. One, in `narrow_fallback_note`, is a
   Maven scenario that names `produces:` as the cause.
2. Non-docstring string literals in the same files: the dispatch prompt states the union. The
   empty-selection fallback note reports what `produces:` offered and states no rule.
3. Markdown and YAML in `docs`, `plugins`, `.specfuse` rules, templates, skills, config and
   example, `specfuse/loop/data` and `README.md`, by sentence: hits describe the union or an
   unrelated use of `produces:`.
4. Comments and docstrings in `scripts/` and `.specfuse/scripts/`: 0 hits. In `tests/`: 4 hits.
   Three describe a scenario or another rule. **One states the old rule:**
   `tests/test_tiered_verification_e2e.py`, module docstring: "A gate may also declare
   `narrow_command` ... to run a cheaper command scoped to the dispatched unit's own declared
   test paths (its `produces:` entries under `tests/`) per attempt".

`grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py`: match on line
14, exit 0. Counter-probe: `verify()` on a unit with empty `produces:` and
`runs_tests: [tests/test_a.py]` handed the stub runner `["tests.test_a"]`.

The file is not among those newer than `PLAN.baseline.json`, so this feature did not edit it.

Not counted, as dated records: `CHANGELOG.md` history and feature folders. This feature's
roadmap detail section stated the old rule in the present tense under "Why". This close reworded
that sentence to "Before this feature, ..." in `.specfuse/roadmap.md`.

`TestShippedExampleLoads` passes inside the oracle run. `cmp` exits 0 for the example,
verification skill and methodology mirror pairs.

Two further probes: on a gate with no `changed_path_map`, an untracked test file does not select
itself (the runner got `FULL`), and `always` alone does not narrow (`FULL`). The second matches
the documents. On the first, `verify()`'s docstring lists changed paths as a source without that
condition. It does not state the `produces:`-only rule.

### Control: the pre-existing test's old call against the pre-feature driver

Fourth close, not re-run. T11 changed only docstrings (T11#3). In a temporary copy carrying the
pre-feature pinned `specfuse/loop/*.py`, the one edited
call in `tests/test_changed_file_test_selection.py` was reverted to
`loop.resolve_narrow_test_selection(...)`. `diff` showed only those two lines differ from the
current file. Run from the checkout with imports resolving to the copy (printed paths confirm it):
exit 0, `Ran 5 tests`, `OK`. A first run from inside the copy, which is not a git repository,
exited 1 (`git rev-parse HEAD` failed in two tests, and a third returned no selection); that run
says nothing about the code.

On the current tree the file passes as it is: fresh,
`python3 -m unittest tests.test_changed_file_test_selection -b`, exit 0, `Ran 5 tests`, `OK`.

### Control: the default selection, old driver against new

Fresh. One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature
pinned build (tree `2516eb89…`, which holds no `runs_tests`) and on this tree; printed module
paths confirm each import. Default, Maven and Gradle shapes, each with a selecting, an empty and
an absent `produces:` (nine cases, the default selecting case holding a duplicate). The unit was
a stand-in object carrying `produces` and an empty `runs_tests`. The two JSON outputs are
byte-identical (`cmp` exit 0). No absent-key escalation trigger fired. `TestDefaultsUnchanged`
also passes in the oracle run. No replay row fell back with its map key present
(`TestFiringRateReplay`, exit 0).

### Controls: red before, on pinned builds (second close, not re-run)

Each ran the test code of that time in a temporary copy carrying older files. Failure counts include
subtests.

| Older file used | Tests run | Result |
|---|---|---|
| pre-feature driver | whole oracle module | exit 1, `Ran 38`, `FAILED (failures=35, errors=8)` |
| pre-T06 driver | `TestChangedPathMap`, `TestFiringRateReplay`, `TestConfigErrors` | exit 1, `Ran 15`, `FAILED (failures=33)` |
| pre-T07 driver | `TestRunsTestsConfigErrors` | `Ran 6`, `FAILED (failures=3)` |
| pre-T08 example | `TestShippedExampleLoads` | `Ran 1`, `FAILED (errors=1)`, `MiniYAMLError` on line 10 |

T06's criterion 1 asked for a failing test name and error line in its RESULT notes. This close
did not find them in the feature folder, so it reconstructed the check. On the pre-T06 driver,
`TestFiringRateReplay.test_every_attempt_narrows_and_selects_the_test_that_caught_it`, edited to
write the old mapping shape and replay the first row, errors with
`MiniYAMLError: line 10: unsupported key 'src/main/resources/specfuse-generator/csharp/**'`. This
is not the exact test text T06 ran.

### Controls: mutations in temporary copies (second close, tree before T09, not re-run)

| Edit made to the copy | Tests run | Result |
|---|---|---|
| `runs_tests:` union removed | `TestRunsTests` | `Ran 5`, `FAILED (failures=3)` |
| "changed test selects itself" removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=1)` |
| feature-folder exclusion removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=6)` |

The replay's paired control, `test_with_one_entry_removed_its_row_falls_back`, passes in the
oracle run: without the C# templates entry, rows 1–4 each fall back. With the full map, no replay
row fell back.

### Unit-named and documentation modules (second close, not re-run)

`HOME` was under `$TMPDIR` for these runs.

- T06 criterion 5 (six modules, including `test_caller_check_ratchet` and
  `test_pin_marker_spawn_sites`): exit 0, `Ran 57 tests`.
- T07 criterion 3 (four modules): exit 0, `Ran 66 tests`.
- T08 criterion 3 (`tests.test_scaffold_data_in_sync` and the oracle module): exit 0,
  `Ran 42 tests`.
- All 29 modules under `tests/` naming `verification.yml.example`, `methodology.md` or
  `verification/SKILL.md`: exit 1, `Ran 335 tests`, `FAILED (failures=2)` in the sandbox. Both
  were installed-wheel tests whose `pip` failed TLS verification (`OSStatus -26276`). Those two,
  re-run alone outside the sandbox: exit 0, `Ran 2 tests`, `OK`.
- `scripts/sync-scaffold.sh` on a temporary copy of the tree, with core vendoring pointed at an
  absent directory: exit 0, `Scaffold data already in sync (43 files checked).` `cmp` exits 0 for
  the example, verification skill and methodology mirror pairs.
- `grep -rn "changed_path_map" docs plugins .specfuse/*.example .specfuse/rules
  .specfuse/templates`: hits in `docs/methodology.md` (names the key only), the verification
  skill and the example. Each hit that describes the shape shows a list of `{paths, tests}`
  entries.
- `grep -rn "resolve_narrow_test_selection" specfuse tests --include='*.py'`: no output, exit 1.
- A grep for the obsolete `produces:`-only wording found uses about other rules and the docstring
  of `select_narrow_test_modules`. The clause 8 section above supersedes that result.
- `python3 -m specfuse.loop.loop --show-narrow` on this repository: for T08, exit 0 with
  `tests: python3 -m unittest tests.test_declared_test_selection -v -b`; for T05, exit 0 with the
  fallback note and the full command; for this unit, no output, exit 0 (`plannext` declares no
  `narrow_command`).
- `python3 -m specfuse.loop.changelog_fragments check`: exit 0 (run again in this close, exit 0).

### Broad run (the driver's, not re-run here)

`events.jsonl` records the latest `broad_run_result` at 02:00:18Z on 2026-11-30 with `ok: true`,
`failing: []`, and `GATE-01.md` matches. It ran after T11. All 18 broad-phase `gate_result` events
of that run are `ok: true`, including `tests` (564.8 s) and `coverage`. Its `tests` log ends
`Ran 5322 tests in 563.561s`, `OK (skipped=4)`. This unit did not run the full suite or any
broad-tier gate.

Seven broad runs are recorded: five green, and two red at 05:54:56Z and 06:12:29Z on 2026-11-29,
after T09. In both red runs `tests` recorded about 900 s against `GATE_TIMEOUT_SECONDS = 900`
(second-hand from the third close, which read the logs as timeouts; the cause of the slowness was
not established).

### Narrowed and fallback attempts (AC2)

T04's counting command was to be in its RESULT notes. This feature folder does not hold it, so
the command below is the first close's reconstruction. Run fresh.

```
python3 -c 'import json,sys; [print(e["correlation_id"], p["gate"], "narrowed" if p["selection"]["narrowed"] else "fallback", p["selection"]) for e in map(json.loads, open(sys.argv[1])) if e["event_type"]=="gate_result" and (p:=e["payload"]).get("phase")=="attempt" and "selection" in p]' .specfuse/features/FEAT-LOOP-2026-0254-project-declared-test-selection/events.jsonl
```

| Attempt | Result | Why |
|---|---|---|
| T04H | narrowed | `produces:` named `tests/test_changed_file_test_selection.py` |
| T05, passing attempt | fallback | no test path in `produces:`, no `runs_tests:`, no map; `unmapped` empty |
| T06 | narrowed | `produces:` named the oracle module |
| T07, passing attempt | narrowed | same |
| T08 | narrowed | same |
| T09 | narrowed | same |
| T10 | narrowed | `runs_tests:` alone (two modules) |
| T11 | narrowed | `runs_tests:` alone (the oracle module) |

**Baseline: 7 narrowed, 1 fallback, of 8 recorded.** Five narrowed from `produces:` and two from
`runs_tests:`. This repository declares no map, so `changed_path_map` and `always` contributed
nothing. The one fallback was an empty selection.

The gate has 14 implementation attempts with an outcome. Six have no `selection`: T01-T04 ran on a
driver pinned before the feature, and the first attempts of T05 and T07 ended `blocked` before
any driver verify. T10 also had an earlier session with no outcome event.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged`; the old-against-new comparison (fresh) |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation (second close); T10's live attempt |
| 3 `changed_path_map` and `always` | proven | `TestChangedPathMap`, from a real file |
| 4 firing rate | proven on fixtures | `TestFiringRateReplay`, from a real file, with its one-entry-removed control; two mutations (second close) |
| 5 recorded | proven | `TestSelectionRecorded`; the eight live events above |
| 6 configuration errors | proven, under the reading stated above | `TestRunsTestsConfigErrors`, `TestConfigErrors`, `TestUnparsableMapIsAConfigError`; the twelve probe results. On a parse failure the gate is not named |
| 7 preview | proven | `TestShowNarrow`; the real CLI run on a broken file; a fresh `--show-narrow` for T11 printed `tests: python3 -m unittest tests.test_declared_test_selection -v -b`, exit 0 |
| 8 documented | **not met** | `TestShippedExampleLoads` and the four named documents pass; one test module docstring states the old rule |
| 9 nothing else changes | met under decision 9a | next section; the driver's broad run |

**One reading to review in clause 3.** The clause says each changed path under `test_roots`
selects itself. The code does so only for a file that exists and that `format` can render. A
deleted test, or a non-test under `test_roots` that matches no entry, forces the full command
(`test_a_deleted_test_file_with_no_entry_falls_back`,
`test_non_test_under_test_roots_with_no_entry_falls_back`). This errs toward running more.

## Pre-existing tests changed

One file: `tests/test_changed_file_test_selection.py`, changed by T04H. This is the call-site edit
decision 9a allows. T04H removed `resolve_narrow_test_selection`, a one-line wrapper left with no
caller outside tests, which `test_caller_check_ratchet` rejects.

| | Call in `test_selection_is_the_union_with_the_declared_paths` |
|---|---|
| before | `loop.resolve_narrow_test_selection(wu, {"specfuse/thing.py": [42]})` |
| after | `loop.resolve_narrow_selection(wu, {"specfuse/thing.py": [42]}).modules` |

**Expected values unchanged.** The test expects `["tests.test_declared", "tests.test_from_map"]`,
then the command `python3 -m unittest tests.test_declared tests.test_from_map`. The old file text
was not diffed (no git; the "before" row is the control's reversal of the call). Instead, the
control above ran the current assertions, with the old call, against the pre-feature driver: all
5 tests passed. So both expected values are what the pre-feature code returns. This does not show
by text comparison that no other assertion in the file was edited; all five pass on both drivers.

`find tests -type f -newer PLAN.baseline.json` (bytecode excluded) lists only that file and
`tests/test_declared_test_selection.py`. The second is new in this feature; T06-T08 rewrote some
of its own cases for the entry shape, and T09 added one class of three tests. T10 and T11 changed
no test.

## What happened

T01-T04 passed first time. T05 blocked on two suite-wide registry checks that T03 and T04 code
broke; the operator added T04H and re-armed T05. The driver stopped on `judge_editing_terminal`,
the operator acknowledged it, and the first close and its judge recorded `not_met`. The operator
chose the list-of-entries shape. T06 and T08 passed first time. T07 blocked on a drafting defect
and passed after a re-arm. The second close recorded `not_met` on one sentence of #3652; T09
passed first time. Two broad runs then reached the 900 s timeout, and a third on the same tree
passed. The third close wrote an advisory `met`; its judge lowered it on clauses 8 (#3654) and 9
(#3655). The operator amended clause 9 (decision 9a) and added T10, whose recorded attempt passed.
The next broad run was clean. The fourth close's first session ended as `zero_token_skip`; its
second recorded `not_met` on two `loop.py` docstrings (#3658), and the judge agreed. T11 passed
first time, the broad run was clean, and this fifth close found the test docstring.

## Cost analysis

Implementation and close figures come from `attempt_outcome.cost_usd` in `events.jsonl`, except
the second close's, which comes from this unit's `re_arm_history` because `events.jsonl` has no
event for it. Judge figures come from the three `judged` events.

| Unit | Planned USD | Actual USD | Actual / planned | Attempts with an outcome |
|---|---|---|---|---|
| T01 | 2.50 | 0.51 | 21% | 1 |
| T02 | 2.00 | 0.56 | 28% | 1 |
| T03 | 3.00 | 0.64 | 21% | 1 |
| T04 | 2.50 | 0.81 | 32% | 1 |
| T04H | 1.00 | 0.31 | 31% | 1 |
| T05 | 2.00 | 1.35 | 68% | 2 (0.77 blocked, 0.59 passed) |
| T06 | 2.00 | 0.56 | 28% | 1 |
| T07 | 0.75 | 0.55 | 73% | 2 (0.31 blocked, 0.24 passed) |
| T08 | 1.25 | 0.29 | 23% | 1 |
| T09 | 0.75 | 0.46 | 62% | 1 |
| T10 | 0.75 | 0.16 | 22% | 1, plus one session with no recorded cost |
| T11 | 0.75 | 0.17 | 23% | 1 |
| Substantive total | 19.25 | 6.38 | 33% | 14 |
| G1-CLOSE, first close | 6.50 (all closes) | 1.57 | - | 1 |
| G1-CLOSE, second close | - | 1.46 | - | 1 |
| G1-CLOSE, third close | - | 1.84 | - | 1 |
| G1-CLOSE, fourth close | - | 1.96 | - | 2 (`zero_token_skip` at 0.00, then passed) |
| G1-CLOSE, this attempt | - | not yet recorded | - | in progress |
| All closes so far | 6.50 | 6.82 | 105% | 5 |
| Units total | 25.75 | 13.20 recorded | 51% so far | 19 recorded |
| First close's judge | not planned per unit | 0.32 | - | 1 |
| Second close's judge | not planned per unit | never written | - | not recorded |
| Third close's judge | not planned per unit | 0.77 | - | 1 |
| Fourth close's judge | not planned per unit | 0.63 | - | 1 |

`PLAN.md` `planned_cost_usd` is 25.75, equal to the sum of the units. The gate budget is 26.00.
Recorded spend with the three recorded judges is 14.92. It leaves out the second close's judge,
T10's session with no outcome, this attempt and its judge. The closes have already passed their
one planned figure, and cost more than the twelve substantive units together.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: two registry checks failed on T03 and T04 code, which T05 could not edit |
| T07 first | `blocked` | null | `agent_reported_blocked`: drafting defect, a criterion named a missing test module |
| T10, earlier session | no outcome event | not recorded | WU-10's body says the session ended while waiting on a background command |
| G1-CLOSE, fourth close first session | `zero_token_skip` | null | not established |

The other twelve recorded implementation attempts passed with `failure_class: null`. The two red
broad runs are gate-level events, not unit attempts: `tests` was classed `tests` and `coverage`
`other` (`no_gate_marker`).

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`, written with `changelog_fragments add` by the earlier closes. This close
added none: T11 changed only docstrings. The operator's judge-edit
acknowledgment covers driver paths, not this list.

1. **Added:** unit frontmatter `runs_tests:`. A non-string value or list item fails lint and the
   unit's parse.
2. **Added:** gate `narrow_selection.changed_path_map`, a list of `{paths, tests}` entries.
3. **Added:** gate `narrow_selection.always`.
4. **Added:** `selection` on per-attempt `gate_result` events.
5. **Changed:** the fallback note names unmapped paths.
6. **Added:** `specfuse run --show-narrow <WU-ID>`; the dispatch prompt and verification skill
   tell sessions to run it.
7. **Changed:** per-attempt verification and `--show-narrow` report a `verification.yml` the
   parser rejects as a CONFIGURATION ERROR instead of raising.

## Notes for the human reviewer

**What happened.** The feature works. One sentence at the top of an older test file still
describes the old selection rule.

**Why it blocks.** The definition of done says no prose surface may still say that. The
requirement does not say which files count.

**Why the loop cannot settle it.** Fixing the sentence edits an existing test, which clause 9
does not allow for this reason. Deciding that test files do not count changes the definition of
done. Both are the operator's call.

| Option | For | Against |
|---|---|---|
| A. Amend clause 8 to name the surfaces it covers (test files outside it) | no code change; ends the pattern of each close finding one more place; clause 9 stays as is | one false sentence stays in a test file unless fixed later; still needs a re-run of the close |
| B. Fix the sentence and amend clause 9 to allow a docstring-only test edit | clause 8 stays as strict as written; no false sentence left | another unit, broad run and close, plus one more amendment; a future sweep may find wording this one missed |

**Recommendation: A.** The clause is about what users and dispatched sessions read, and a closed
list gives the next close a finite check. The stale sentence can go through the bug lane, outside
this feature. Closes have already cost more than the implementation.

- **Decide whether the parse-failure message is enough** for clause 6. It does not name the gate.
- **The broad `tests` gate has a 900 s cap.** Recorded green runs include 669 s and 565 s, and two
  runs hit the cap. Not part of this feature, and not filed.
- From the code, untested: under the default `python_module` format, a changed helper module
  under `tests/` selects itself, on a gate with a map, even though it holds no tests.

## What the loop did NOT verify

- **Wall-clock savings and fallback rate on a real non-Python project.** Only fixtures and stub
  runners ran. The baseline above is this Python repository with no map. See `PLAN.md`
  "Post-merge checklist", first line.
- **Real `mvn`, `gradle` or `dotnet` acceptance of the rendered selection.** No build tool ran.
  Maven: the checklist's first line (the generator run). `dotnet test --filter`: its second line.
  Gradle: no checklist line; see `FOLLOW-UPS.md` "Recommended follow-ups, not filed".
- **Whether sessions actually run `--show-narrow`.** The prompt and skill say to. No session
  transcript was checked. The checklist's second line covers only whether the printed command
  matches the driver's. Uptake is in the same "Recommended follow-ups" list.
- **T10's non-comment-line check** on `.specfuse/verification.yml`, which needs `git diff`.
- **Prose outside the searched surfaces and word patterns.** The clause 8 searches are
  keyword-based, so a restatement of the rule in other words could be missed.
- **The installed CLI.** T09's summary says the `specfuse` on PATH rejects `--show-narrow`; this
  close ran the checkout's module.
- **Why two broad runs were slow enough to time out, and why the fourth close's first session
  ended with no tokens.**
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
