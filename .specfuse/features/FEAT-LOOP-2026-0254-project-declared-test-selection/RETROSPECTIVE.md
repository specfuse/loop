# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`not_met` (advisory; the judge concludes). This is the re-close. The map now works from a real
`.specfuse/verification.yml`, the shipped example loads, and #3653 is fixed. One narrow gap
remains: a `changed_path_map` written as a path-keyed mapping ends in a bare `MiniYAMLError`
from `verify()` and `--show-narrow`, not in a CONFIGURATION ERROR (clause 6, and one sentence of
#3652's re-run condition). See `FOLLOW-UPS.md`.

The first close, also `not_met`, found two defects: no path-keyed map could be written in a real
file (#3652), and `runs_tests: [3]` passed the unit's parse (#3653). Decision 2a changed the map
to a list of entries, and T06–T08 implemented it.

## Measurements

Everything here ran fresh in this close unless a line says otherwise. No git command was typed.
Tests and probes ran git inside their own temporary repositories. Probes, mutated copies and
copies carrying older driver builds lived under `$TMPDIR`. This close edited no file under
`specfuse/` or `scripts/`.

carried forward: 23 criteria, re-measured: 12

The carried entries cover `loop.py`, which T06 and T07 changed after those entries were proved.
They are carried as the dispatch worklist directs. The fresh `feature_oracle` run includes their
test classes, and the three mutations below repeat T01#4 and T03#4 on the current tree. The
dict-config notes in the T03#2 and T03#3 ledger entries are out of date: every class now loads a
real file.

### feature_oracle: PASS

`python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 38 tests`, `OK`.
`grep -nE "skip(Test|If|Unless)?\b" tests/test_declared_test_selection.py`: no output, exit 1.
`_RepoCase._run` writes each gate under test to `.specfuse/verification.yml` and calls
`loop.verify()` without `cfg=`. A grep for `cfg=` in the module finds nothing.

### Follow-up re-run conditions, as amended by decision 2a

| Part of the condition | Check | Result |
|---|---|---|
| #3652: the entry shape loads | probe through `load_verification()`, path and glob values inside an entry | loads, exit 0 |
| #3652: `_miniyaml.py` unchanged | `cmp` against the pre-feature pinned build (tree `2516eb89…`) | exit 0 |
| #3652: parser equivalence | `python3 -m unittest tests.test_miniyaml_equivalence -v -b` | exit 0, 13 tests |
| #3652: replay from a real file, six rows narrow | `TestFiringRateReplay` in the oracle run | exit 0 |
| #3652: shipped example loads | `TestShippedExampleLoads` in the oracle run | exit 0 |
| #3652: an unreadable key ends in a CONFIGURATION ERROR | probe of a `"docs/**": []` mapping | **fails** |
| #3653: all of it | direct probe (exit 0) and the pinning test | satisfied |

The failing row: `loop.verify()` and `loop.show_narrow()` raise
`MiniYAMLError: line 7: unsupported key '"docs/**"' — keys must match [A-Za-z_][A-Za-z0-9_-]*`.
`loop.run()` catches the same error in its preflight, returns 1, and prints
`.specfuse/verification.yml is malformed — line 7: …` and `Fix the file and re-run. No WUs were
touched.` The probe script itself exited 0. An unquoted path key and a path key beside `paths:`
inside an entry also raise `MiniYAMLError` on load. A plain-name mapping (`docs: []`) loads and
gets the intended error, which shows the list shape.

So #3652's condition does not pass in full. The old "Known limit" sentence was nevertheless
false: it described keyed maps and said the shipped example fails to load. This close removed
that fragment and wrote a replacement with `changelog_fragments add`. The new text describes the
entry shape and states only the remaining limit.

### Control: the default selection, old driver against new

One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature pinned
build and on this tree: default, Maven and Gradle shapes, each with a selecting, an empty and an
absent `produces:` (nine cases, the default selecting case holding a duplicate). The two JSON
outputs are byte-identical (`cmp` exit 0). No absent-key escalation trigger fired.

### Controls: red before, on pinned builds

Each ran the current test code in a temporary copy carrying older files. Failure counts include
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

### Controls: mutations in temporary copies of the current tree

| Edit made to the copy | Tests run | Result |
|---|---|---|
| `runs_tests:` union removed | `TestRunsTests` | `Ran 5`, `FAILED (failures=3)` |
| "changed test selects itself" removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=1)` |
| feature-folder exclusion removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=6)` |

The replay's paired control, `test_with_one_entry_removed_its_row_falls_back`, passes in the
oracle run: without the C# templates entry, rows 1–4 each fall back. With the full map, no replay
row fell back.

### Unit-named and documentation modules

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
- A grep for the obsolete `produces:`-only wording found uses about other rules (the deliverable
  diff, authoring, autonomy stop classes) and the docstring of `select_narrow_test_modules`.
- `python3 -m specfuse.loop.loop --show-narrow` on this repository: for T08, exit 0 with
  `tests: python3 -m unittest tests.test_declared_test_selection -v -b`; for T05, exit 0 with the
  fallback note and the full command; for this unit, no output, exit 0 (`plannext` declares no
  `narrow_command`).
- `python3 -m specfuse.loop.changelog_fragments check`: exit 0.

### Broad run (the driver's, not re-run here)

`events.jsonl` records `broad_run_result` at 03:09:03Z with `ok: true`, `failing: []`, and
`GATE-01.md` matches. The broad-phase `gate_result` events after T08 are all `ok: true`,
including `tests` (657.5 s) and `coverage`. `find specfuse tests scripts docs plugins -type f
-newer` a marker stamped at that time, leaving out `__pycache__` and egg-info, listed nothing.
This unit did not run the full suite or any broad-tier gate.

### Narrowed and fallback attempts (AC2)

T04's counting command was to be in its RESULT notes. This close did not find it in the feature
folder, so the command below is the first close's reconstruction.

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

**Baseline: 4 narrowed, 1 fallback, of 5 recorded.** All four narrowed attempts came from
`produces:`. This repository declares no map and these units declare no `runs_tests:`, so the
new sources contributed nothing. The one fallback was an empty selection.

The gate had 11 implementation attempts. Six are not recorded: T01–T04 ran on a driver pinned
before the feature, and the first attempts of T05 and T07 ended `blocked` before any driver
verify.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by, or why not |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged`; the old-against-new comparison |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation |
| 3 `changed_path_map` and `always` | proven | `TestChangedPathMap`, from a real file |
| 4 firing rate | proven on fixtures | `TestFiringRateReplay`, from a real file, with its one-entry-removed control; two mutations |
| 5 recorded | proven | `TestSelectionRecorded`; the five live events above |
| 6 configuration errors | **not met** | `TestRunsTestsConfigErrors` and `TestConfigErrors` pass. A path-keyed map mapping raises a bare `MiniYAMLError` from `verify()` |
| 7 preview | proven | `TestShowNarrow`; the live previews |
| 8 documented | proven | `TestShippedExampleLoads`; the greps above |
| 9 nothing else changes | proven, with one named edit | next section; the driver's broad run |

**One reading to review in clause 3.** The clause says each changed path under `test_roots`
selects itself. The code does so only for a file that exists and that `format` can render. A
deleted test, or a non-test under `test_roots` that matches no entry, forces the full command
(`test_a_deleted_test_file_with_no_entry_falls_back`,
`test_non_test_under_test_roots_with_no_entry_falls_back`). This errs toward running more.

## Pre-existing tests changed

One file: `tests/test_changed_file_test_selection.py`, changed by T04H. T04H removed
`resolve_narrow_test_selection`, a one-line wrapper that T04 had left with no caller outside
tests, which `test_caller_check_ratchet` rejects. The test that called it now reads
`loop.resolve_narrow_selection(...).modules` and expects
`["tests.test_declared", "tests.test_from_map"]`. The old file text was not diffed (no git), so
"no assertion weakened" rests on that assertion and on T04H criterion 3. A removed function
forced this edit, not new report text, so it is outside the one kind of edit clause 9 names.

`find tests -type f -newer PLAN.baseline.json` lists only that file and
`tests/test_declared_test_selection.py`. The second is new in this feature; T06–T08 rewrote some
of its own cases for the entry shape.

## What happened

T01–T04 passed first time. T05 blocked on two suite-wide registry checks that T03 and T04 code
broke; the operator added T04H and re-armed T05. The driver stopped on `judge_editing_terminal`,
the operator acknowledged it, and the first close and its judge both recorded `not_met`. The
operator chose the list-of-entries shape. T06 and T08 passed first time. T07 blocked on a
drafting defect (its criteria named a test module that does not exist) and passed after a re-arm.
The broad run was clean.

## Cost analysis

Actual figures come from `attempt_outcome.cost_usd` in `events.jsonl`; the judge figure comes
from the `judged` event.

| Unit | Planned USD | Actual USD | Actual / planned | Attempts |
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
| Substantive total | 17.00 | 5.58 | 33% | 11 |
| G1-CLOSE, first close | 5.00 (both closes) | 1.57 | — | 1 |
| G1-CLOSE, re-close | — | not yet recorded | — | in progress |
| Units total | 22.00 | 7.15 recorded | 32% so far | 12 recorded |
| First close's judge | not planned per unit | 0.32 | — | 1 |

`PLAN.md` `planned_cost_usd` is 22.00, equal to the sum of the units. The gate budget is 26.00.
Recorded spend with the judge is 7.47. The re-close and its judge are not in that figure.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: two registry checks failed on T03 and T04 code, which T05 could not edit |
| T07 first | `blocked` | null | `agent_reported_blocked`: drafting defect, a criterion named a missing test module |

The other ten recorded attempts passed with `failure_class: null`.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`. The operator's judge-edit acknowledgment covers driver paths, not this
list.

1. **Added:** unit frontmatter `runs_tests:`. A non-string value or list item fails lint and the
   unit's parse.
2. **Added:** gate `narrow_selection.changed_path_map`, a list of `{paths, tests}` entries. Its
   fragment was replaced in this close and states the remaining limit.
3. **Added:** gate `narrow_selection.always`.
4. **Added:** `selection` on per-attempt `gate_result` events.
5. **Changed:** the fallback note names unmapped paths.
6. **Added:** `specfuse run --show-narrow <WU-ID>`; the dispatch prompt and verification skill
   tell sessions to run it.

## Notes for the human reviewer

- **The open item is small.** A correctly written map works. The gap is the wording and shape of
  the error for one wrong way of writing it, and `specfuse run` already refuses that file before
  touching any unit. The choice is to fix it or to amend clause 6; `FOLLOW-UPS.md` gives both.
- The post-merge checklist's generator line is no longer blocked: #3562's map can be written.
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
- **The first close's finding that the installed CLI rejects `--show-narrow`** was not rechecked.
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
