# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`not_met` (advisory). This is the fourth close. One criterion has a counterexample: Definition of
done 8 says no prose surface still states that the selection is `produces:` only, and two
docstrings in `specfuse/loop/loop.py` still do. `FOLLOW-UPS.md` holds the one open entry.

**Behaviour is not in question.** The `feature_oracle` passes, the driver's broad run is clean,
and no escalation trigger fired (no surviving skip, no changed absent-key command, no replay row
falling back with its key present). What fails is two stale sentences.

**The reading used.** This close counts a Python docstring as a prose surface. T10 treated YAML
comments as such, and the third close's judge did too (#3654). `verify()`'s docstring ties
narrowing to `produces:`. `select_narrow_test_modules`'s docstring says an empty `produces:` half
leads `resolve_narrow_command` to the full command, which a probe shows is false. A reader who
limits clause 8 to user-facing documents and config would reach the opposite result. That limit is
not in the clause, so choosing it is the operator's decision, not this close's.

**Earlier closes did not count it.** The second close's sweep, as the third close quoted it, saw
the `select_narrow_test_modules` docstring and did not count it. The third close's text does not
mention the `verify()` docstring.

## Measurements

"Fresh" means run in this fourth close. A line marked "second close" is quoted from that close and
was not re-run. No git command was typed. Tests and probes ran git inside temporary repositories,
and `tests.test_changed_file_test_selection` reads this checkout's `HEAD`. Probes and copies
carrying older driver builds lived under `$TMPDIR`. This close edited no file under `specfuse/` or
`scripts/`.

carried forward: 35 criteria, re-measured: 7

The seven are T09's three and T10's four. Six are recorded `pass` in `GATE-01-CRITERIA.md`. T10#1
is recorded `unverified`; see its row. The first attempt of this close cycle started a session at
23:37:39Z that ended at 01:17:06Z the next day with no `attempt_outcome` event. This file still
held the third close's text when this attempt began, and nothing is inherited from that session.

### feature_oracle: PASS

Fresh. `python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 41 tests`,
`OK`. `grep -nE "skip(Test|If|Unless)?\b" tests/test_declared_test_selection.py`: no output,
exit 1. `grep -n "cfg=" tests/test_declared_test_selection.py`: no output, exit 1.

### T09's and T10's criteria

| Criterion | Check (fresh) | Result |
|---|---|---|
| T09#1 red before | `TestUnparsableMapIsAConfigError` with the `loop.py` pinned at T09's start (tree `58761aca…`), in a temporary copy | exit 1, `Ran 3`, `FAILED (errors=3)`, each a `MiniYAMLError` on line 7 |
| T09#1 green after | the same class, inside the oracle run | exit 0 |
| T09#2 readable files unchanged | `TestConfigErrors`, `TestShowNarrow`, `TestShippedExampleLoads` inside the oracle run | exit 0. Old test text not diffed |
| T09#3 parser unchanged | `cmp` of `_miniyaml.py` against the pre-feature pinned build (tree `2516eb89…`), in place of the barred `git diff` | exit 0 |
| T09#3 named modules | the four modules the criterion names | exit 0, `Ran 105 tests`, `OK` |
| T10#1 live config comment | read of the comment; `runs_tests:`-only probe | the comment names the union, both fallbacks and `--show-narrow`. **The non-comment-line `git diff` check was not run** |
| T10#2 example comment and mirror | read of line 101-104; `sync-scaffold.sh` on a temporary copy with core vendoring pointed at an absent directory; `cmp` of the mirror pair | `Scaffold data already in sync (43 files checked).`, exit 0; `cmp` exit 0 |
| T10#3 greps | both commands as written | exit 1 and exit 1 |
| T10#4 loader and modules | the loader one-liner; `tests.test_scaffold_data_in_sync` run with `tests.test_changed_file_test_selection`; the oracle module run separately | prints `python3 -m unittest {selected_test_modules} -v -b`, exit 0; `Ran 9`, `OK`; `Ran 41`, `OK` |

### Follow-up re-run conditions

The exit codes are tabled in `FOLLOW-UPS.md` "Discharged". The probe for #3652 used a quoted path
key, an unquoted path key, an unquoted glob key with a block value, a path key beside `paths:`
inside an entry, a flow mapping and a plain-name mapping. All twelve calls reported a
CONFIGURATION ERROR, ran no gate, raised nothing and, where the message was captured from
`verify()`, showed the list shape. The probe exited 0. The "Known limit" count is 0 in all seven
fragments.

### Clause 6: what the parse-failure message names

For the five shapes the parser rejects, the message names `.specfuse/verification.yml`, the line
and the parser's reason, **not the gate**. The plain-name mapping, which loads, also names
`gate 'tests'`. The parser raises before there is a gate object to name. This close reads clause
6's "the gate and the entry" as applying to shape checks on a file that loads. The third close
stated the same reading, and its judge's two findings did not include clause 6.

### Clause 8: prose surfaces still stating the old rule

Fresh. A search of the live config, the example, `.specfuse/rules`, `.specfuse/templates`,
`.specfuse/skills`, `plugins`, `docs` and `specfuse` for `produces` near "select" or "narrow",
and a second search for `declared test`, `test paths`, `selects nothing` and `empty selection`.
The config, example, skill, methodology and dispatch-prompt hits describe the union or an empty
union. Two docstrings in `specfuse/loop/loop.py` do not:

| Docstring | Command | Exit |
|---|---|---|
| `verify()` | `grep -n "of its full one when the WU's \`produces:\` selects" specfuse/loop/loop.py` | 0 (match, line 8731) |
| `select_narrow_test_modules` | `grep -n "whose \`produces:\` names no test path selects nothing here" specfuse/loop/loop.py` | 0 (match, line 7899) |

Counter-probe: `verify()` on a unit with empty `produces:` and `runs_tests: [tests/test_a.py]`
returned `ok=True` and the stub runner received `["tests.test_a"]` (exit 0).

### Control: the pre-existing test's old call against the pre-feature driver

Fresh. In a temporary copy carrying the pre-feature pinned `specfuse/loop/*.py`, the one edited
call in `tests/test_changed_file_test_selection.py` was reverted to
`loop.resolve_narrow_test_selection(...)`. `diff` showed only those two lines differ from the
current file. Run from the checkout with imports resolving to the copy (printed paths confirm it):
exit 0, `Ran 5 tests`, `OK`. A first run from inside the copy, which is not a git repository,
exited 1 (`git rev-parse HEAD` failed in two tests, and a third returned no selection); that run
says nothing about the code.

On the current tree the file passes as it is (in the `Ran 9` run above).

### Control: the default selection, old driver against new

Third close, not re-run. T10 changed no code.
One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature
pinned build and on this tree: default, Maven and Gradle shapes, each with a selecting, an empty
and an absent `produces:` (nine cases, the default selecting case holding a duplicate). The two
JSON outputs are byte-identical (`cmp` exit 0). No absent-key escalation trigger fired.
`TestDefaultsUnchanged` also passes in this close's oracle run. No replay row fell back with its map key
present (`TestFiringRateReplay`, exit 0).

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

`events.jsonl` records the latest `broad_run_result` at 23:37:38Z on 2026-11-29 with `ok: true`,
`failing: []`, and `GATE-01.md` matches. All 18 broad-phase `gate_result` events of that run are
`ok: true`, including `tests` (669.1 s) and `coverage`. Its `tests` log ends `Ran 5322 tests`,
`OK (skipped=4)`. A modification-time search of `specfuse`, `tests`, `scripts`, `docs`, `plugins`,
`changelog.d` and `.specfuse`, run before this close wrote anything, listed only `GATE-01.md`,
this unit's file, `events.jsonl`, `STATUS.json` and two gate logs as newer. This unit did not run
the full suite or any broad-tier gate.

Six broad runs are recorded: four green, and two red at 05:54:56Z and 06:12:29Z, after T09. In
both red runs `tests` recorded about 900 s against `GATE_TIMEOUT_SECONDS = 900` (second-hand from
the third close, which read the logs as timeouts; the cause of the slowness was not established).
The recorded `failure_signature` quotes a test line ending `... ok`.

### Narrowed and fallback attempts (AC2)

T04's counting command was to be in its RESULT notes. This feature folder does not hold it, so
the command below is the first close's reconstruction. Run fresh.

```
python3 -c 'import json,sys; [print(e["correlation_id"], p["gate"], "narrowed" if p["selection"]["narrowed"] else "fallback", p["selection"]) for e in map(json.loads, open(sys.argv[1])) if e["event_type"]=="gate_result" and (p:=e["payload"]).get("phase")=="attempt" and "selection" in p]' .specfuse/features/FEAT-LOOP-2026-0254-project-declared-test-selection/events.jsonl
```

| Attempt | Result | Why |
|---|---|---|
| T04H | narrowed | `produces:` named `tests/test_changed_file_test_selection.py`; `tests` took 0.4 s |
| T05, passing attempt | fallback | no test path in `produces:`, no `runs_tests:`, no map; `unmapped` empty; 687.2 s |
| T06 | narrowed | `produces:` named the oracle module; 12.9 s |
| T07, passing attempt | narrowed | same; 16.4 s |
| T08 | narrowed | same; 13.0 s |
| T09 | narrowed | same; 7.5 s |
| T10 | narrowed | `runs_tests:` alone (two modules); `produces:` held no test path; 14.3 s |

**Baseline: 6 narrowed, 1 fallback, of 7 recorded.** Five narrowed from `produces:` and one, T10,
from `runs_tests:`. This repository declares no map, so `changed_path_map` and `always`
contributed nothing. The one fallback was an empty selection.

The gate has 13 implementation attempts with an outcome. Six have no `selection`: T01-T04 ran on a
driver pinned before the feature, and the first attempts of T05 and T07 ended `blocked` before
any driver verify. T10 also had an earlier session (22:31Z to 23:13Z) with no outcome event.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged`; the old-against-new comparison (third close) |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation (second close); T10's live attempt |
| 3 `changed_path_map` and `always` | proven | `TestChangedPathMap`, from a real file |
| 4 firing rate | proven on fixtures | `TestFiringRateReplay`, from a real file, with its one-entry-removed control; two mutations (second close) |
| 5 recorded | proven | `TestSelectionRecorded`; the seven live events above |
| 6 configuration errors | proven, under the reading stated above | `TestRunsTestsConfigErrors`, `TestConfigErrors`, `TestUnparsableMapIsAConfigError`; the twelve probe results. On a parse failure the gate is not named |
| 7 preview | proven | `TestShowNarrow`; the real CLI run on a broken file; a fresh `--show-narrow` for T10 printed `tests: python3 -m unittest tests.test_declared_test_selection tests.test_scaffold_data_in_sync -v -b`, exit 0 |
| 8 documented | **not met** | `TestShippedExampleLoads` and the four named documents pass; two docstrings state the old rule |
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
of its own cases for the entry shape, and T09 added one class of three tests. T10 changed no test.

## What happened

T01-T04 passed first time. T05 blocked on two suite-wide registry checks that T03 and T04 code
broke; the operator added T04H and re-armed T05. The driver stopped on `judge_editing_terminal`,
the operator acknowledged it, and the first close and its judge recorded `not_met`. The operator
chose the list-of-entries shape. T06 and T08 passed first time. T07 blocked on a drafting defect
and passed after a re-arm. The second close recorded `not_met` on one sentence of #3652; T09
passed first time. Two broad runs then reached the 900 s timeout, and a third on the same tree
passed. The third close wrote an advisory `met`; its judge lowered it on clauses 8 (#3654) and 9
(#3655). The operator amended clause 9 (decision 9a) and added T10, whose recorded attempt passed.
The next broad run was clean. The first session of this close cycle left no outcome.

## Cost analysis

Implementation figures come from `attempt_outcome.cost_usd` in `events.jsonl`. The first and third
close figures match their events; the second close's comes from this unit's `re_arm_history`,
because `events.jsonl` has no event for it. Judge figures come from the two `judged` events.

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
| Substantive total | 18.50 | 6.21 | 34% | 13 |
| G1-CLOSE, first close | 6.50 (all closes) | 1.57 | - | 1 |
| G1-CLOSE, second close | - | 1.46 | - | 1 |
| G1-CLOSE, third close | - | 1.84 | - | 1 |
| G1-CLOSE, fourth cycle, first session | - | not recorded | - | 0 |
| G1-CLOSE, this attempt | - | not yet recorded | - | in progress |
| Units total | 25.00 | 11.07 recorded | 44% so far | 16 recorded |
| First close's judge | not planned per unit | 0.32 | - | 1 |
| Second close's judge | not planned per unit | never written | - | not recorded |
| Third close's judge | not planned per unit | 0.77 | - | 1 |

`PLAN.md` `planned_cost_usd` is 25.00, equal to the sum of the units. The gate budget is 26.00.
Recorded spend with the two recorded judges is 12.16. It leaves out the second close's judge, the
two sessions with no outcome, this attempt and its judge. The closes have one planned figure of
6.50 between them; the three recorded ones spent 4.86.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: two registry checks failed on T03 and T04 code, which T05 could not edit |
| T07 first | `blocked` | null | `agent_reported_blocked`: drafting defect, a criterion named a missing test module |
| T10, earlier session | no outcome event | not recorded | WU-10's body says the session ended while waiting on a background command |
| G1-CLOSE, fourth cycle first session | no outcome event | not recorded | not established |

The other eleven recorded implementation attempts passed with `failure_class: null`. The two red
broad runs are gate-level events, not unit attempts: `tests` was classed `tests` and `coverage`
`other` (`no_gate_marker`).

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`, written with `changelog_fragments add` by the earlier closes. This close
read all seven and added none: T10 changed only comments. The operator's judge-edit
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

- **What is left is two docstrings.** Either a small comment-only repair in `loop.py`, or an
  amendment to clause 8 naming the surfaces it covers. The repair keeps the clause as written and
  costs one more unit, a broad run and a close. The amendment costs no code but leaves two false
  sentences in the driver. This close recommends the repair, with its re-run condition's search
  covering all of `specfuse/loop/*.py` so a further stale sentence does not cost another cycle.
- **Decide whether the parse-failure message is enough** for clause 6. It does not name the gate.
- **The broad `tests` gate has little room under its 900 s cap.** Recorded green runs include
  669 s, and two runs hit the cap. Not part of this feature, and not filed.
- From the code, untested: under the default `python_module` format, a changed helper module
  under `tests/` selects itself even though it holds no tests.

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
- **The installed CLI.** T09's summary says the `specfuse` on PATH rejects `--show-narrow`; this
  close ran the checkout's module.
- **Why two broad runs were slow enough to time out, and why this cycle's first close session
  left no outcome.**
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
