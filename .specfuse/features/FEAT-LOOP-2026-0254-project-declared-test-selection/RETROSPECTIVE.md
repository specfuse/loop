# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`met` (advisory; the judge concludes). This is the third close. T09 discharged the one entry the
second close left open: a `changed_path_map` the parser rejects is now a CONFIGURATION ERROR from
`verify()` and `--show-narrow`.

**One point to read before accepting this.** For a file the parser rejects, the message names the
file, the line and the parser's reason, but not the gate. Clause 6 lists "the gate and the entry"
among the things a refusal names. This close reads that list as applying to shape checks on a
file that loads. The follow-up's re-run condition and T09's criterion 1 ask for the file (and, in
T09, the line), and both pass. A reader who applies the whole list to unparsable files would
conclude `not_met`. See "Clause 6: what the parse-failure message names" under Measurements.

The first close recorded `not_met` on two defects: no path-keyed map could be written in a real
file (#3652), and `runs_tests: [3]` passed the unit's parse (#3653). Decision 2a changed the map to
a list of entries, and T06–T08 implemented it. The second close recorded `not_met` on one sentence
of #3652.

## Measurements

"Fresh" means run in this third close. A line marked "second close" is quoted from that close and
was not re-run. No git command was typed. Tests and probes ran git inside their own temporary
repositories. Probes and copies carrying older driver builds lived under `$TMPDIR`. This close
edited no file under `specfuse/` or `scripts/`.

carried forward: 35 criteria, re-measured: 3

The three re-measured criteria are T09's. The carried entries cover `loop.py`, which T09 changed
after most of them were proved. They are carried as the dispatch worklist directs. The fresh
`feature_oracle` run includes their test classes, and the old-against-new default comparison was
repeated on this tree.

### feature_oracle: PASS

Fresh. `python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 41 tests`,
`OK`. `grep -nE "skip(Test|If|Unless)?\b" tests/test_declared_test_selection.py`: no output,
exit 1. A grep for `cfg=` in the module finds nothing (exit 1).

### T09's criteria

| Criterion | Check (fresh) | Result |
|---|---|---|
| 1 red before | `TestUnparsableMapIsAConfigError` against the driver pinned at T09's start (tree `58761aca…`), in a temporary copy | exit 1, `Ran 3`, `FAILED (errors=3)`, each a bare `MiniYAMLError` on line 7 |
| 1 green after | the same class, inside the oracle run | exit 0 |
| 2 readable files unchanged | `TestConfigErrors`, `TestShowNarrow`, `TestShippedExampleLoads` inside the oracle run | exit 0. The old test text was not diffed |
| 3 parser unchanged | `git diff` is barred here; `cmp` of `_miniyaml.py` against the pre-feature pinned build (tree `2516eb89…`) | exit 0 |
| 3 named modules | the four modules the criterion names | exit 0, `Ran 105 tests`, `OK` |

The first line of the red-before error was
`specfuse.loop._miniyaml.MiniYAMLError: line 7: unsupported key '"docs/**"' …`.

T09's escalation trigger asks whether a caller relies on `MiniYAMLError` leaving `verify()`. The
driver reaches `verify` through `verify_fn`; that call has a `try`/`finally` and no `except`. The
`except _miniyaml.MiniYAMLError` handlers read for this check wrap frontmatter reads, RESULT
parsing, unit and graph loading, and `run()`'s preflight, not `verify()`.

### Follow-up re-run condition (the one open entry)

| Part of the condition | Check (fresh) | Result |
|---|---|---|
| `verify()` reports a CONFIGURATION ERROR naming `.specfuse/verification.yml` | probe on a real file | `ok=False`, message as required, no gate ran |
| `--show-narrow` does the same | probe of `loop.show_narrow()`, and the real command `python3 -m specfuse.loop.loop --show-narrow` in a temporary directory | return 1 and CLI exit 1, message on stderr, no traceback |
| a test pins it | `TestUnparsableMapIsAConfigError` | exit 0; red on the pre-T09 driver |
| `_miniyaml.py` unchanged | `cmp` above | exit 0 |
| parser equivalence green | `python3 -m unittest tests.test_miniyaml_equivalence -v -b` | exit 0, 13 tests |
| then drop the "Known limit" sentence | fragment removed and re-added with `changelog_fragments add` | `grep -c "Known limit"` is 0 in every fragment of this feature |

The probe went beyond T09's test: six wrong ways of writing the map, each through both
`verify()` and `show_narrow()`. All twelve results were a CONFIGURATION ERROR with no gate run,
and nothing raised. The six were a quoted path key, an unquoted path key, an unquoted glob key
with a block value, a path key beside `paths:` inside an entry, a flow mapping, and a plain-name
mapping. All twelve messages showed the list shape. The probe script exited 0.

#3652's other clauses and #3653's condition were satisfied at the second close; their pinning
tests (`TestFiringRateReplay`, `TestShippedExampleLoads`, `TestRunsTestsConfigErrors`) pass in the
fresh oracle run.

### Clause 6: what the parse-failure message names

For the quoted path key the full message was:

> `CONFIGURATION ERROR: .specfuse/verification.yml is malformed — line 7: unsupported key
> '"docs/**"' — keys must match [A-Za-z_][A-Za-z0-9_-]*. This is not a work-unit failure — fix
> verification.yml and re-run.` followed by the `changed_path_map` list shape.

| Named by the message | Five key-rejection and flow-mapping shapes (parse failure) | Plain-name mapping (file loads) |
|---|---|---|
| `.specfuse/verification.yml` | yes | yes |
| gate | **no** | yes (`gate 'tests'`) |
| entry | the line number in all five; the offending key text in the four key rejections, not in the flow mapping | yes (`entry 0 (key 'docs')`) |

The parser raises before there is a gate object to name. The second close's follow-up listed
"does not name the gate or entry" among the shortfalls it saw, but its re-run condition asked only
for a CONFIGURATION ERROR naming the file.

### Control: the default selection, old driver against new

Fresh. One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature
pinned build and on this tree: default, Maven and Gradle shapes, each with a selecting, an empty
and an absent `produces:` (nine cases, the default selecting case holding a duplicate). The two
JSON outputs are byte-identical (`cmp` exit 0). No absent-key escalation trigger fired.
`TestDefaultsUnchanged` also passes in the oracle run. No replay row fell back with its map key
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
- A grep for the obsolete `produces:`-only wording found uses about other rules (the deliverable
  diff, authoring, autonomy stop classes) and the docstring of `select_narrow_test_modules`.
- `python3 -m specfuse.loop.loop --show-narrow` on this repository: for T08, exit 0 with
  `tests: python3 -m unittest tests.test_declared_test_selection -v -b`; for T05, exit 0 with the
  fallback note and the full command; for this unit, no output, exit 0 (`plannext` declares no
  `narrow_command`).
- `python3 -m specfuse.loop.changelog_fragments check`: exit 0 (run again in this close after the
  fragment edits, exit 0).

### Broad run (the driver's, not re-run here)

`events.jsonl` records `broad_run_result` at 07:51:46Z with `ok: true`, `failing: []`, and
`GATE-01.md` matches. All 18 broad-phase `gate_result` events of that run are `ok: true`,
including `tests` (546.6 s) and `coverage`. Its `tests` log ends `Ran 5322 tests`,
`OK (skipped=4)`. A search of `specfuse`, `tests`, `scripts`, `docs` and `plugins` for files newer
than that time, leaving out `__pycache__` and egg-info, listed nothing. This unit did not run the
full suite or any broad-tier gate.

**Two broad runs went red before it**, at 05:54:56Z and 06:12:29Z, after T09. In both, `tests`
recorded 900.4 s and 900.1 s against `GATE_TIMEOUT_SECONDS = 900`, and each log stops partway
through the suite with no `Ran` line and no failing test found by a search for `FAIL:`/`ERROR:`
lines. `coverage`, which needs `tests`, failed with it. The recorded tree string is identical
across all three runs, so the green run tested the same tree. This close reads both as timeouts;
it did not establish why those runs were slow. The `failure_signature` recorded for them quotes a
test line ending `... ok`, which does not describe a failure. The `tests` gate took 517.1 s and
657.5 s in the two earlier green broad runs.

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

**Baseline: 5 narrowed, 1 fallback, of 6 recorded.** All five narrowed attempts came from
`produces:`. This repository declares no map and these units declare no `runs_tests:`, so the
new sources contributed nothing. The one fallback was an empty selection.

The gate had 12 implementation attempts. Six are not recorded: T01–T04 ran on a driver pinned
before the feature, and the first attempts of T05 and T07 ended `blocked` before any driver
verify.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged`; the old-against-new comparison |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation (second close) |
| 3 `changed_path_map` and `always` | proven | `TestChangedPathMap`, from a real file |
| 4 firing rate | proven on fixtures | `TestFiringRateReplay`, from a real file, with its one-entry-removed control; two mutations (second close) |
| 5 recorded | proven | `TestSelectionRecorded`; the six live events above |
| 6 configuration errors | proven, under the reading stated in the Verdict | `TestRunsTestsConfigErrors`, `TestConfigErrors`, `TestUnparsableMapIsAConfigError`; the twelve probe results. On a parse failure the gate is not named |
| 7 preview | proven | `TestShowNarrow`; the real CLI run on a broken file; the live previews (second close) |
| 8 documented | proven | `TestShippedExampleLoads`; the greps above (second close) |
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
of its own cases for the entry shape, and T09 added one class of three tests.

## What happened

T01–T04 passed first time. T05 blocked on two suite-wide registry checks that T03 and T04 code
broke; the operator added T04H and re-armed T05. The driver stopped on `judge_editing_terminal`,
the operator acknowledged it, and the first close and its judge both recorded `not_met`. The
operator chose the list-of-entries shape. T06 and T08 passed first time. T07 blocked on a
drafting defect (its criteria named a test module that does not exist) and passed after a re-arm.
The broad run was clean. The second close recorded `not_met`; T09 passed first time. The
second close's re-arm entry says the driver crashed on a full disk before writing that
attempt's judge cost, and `events.jsonl` holds no event for that close. Two broad runs then
reached the 900 s gate timeout, and a third on the same tree passed.

## Cost analysis

Implementation figures come from `attempt_outcome.cost_usd` in `events.jsonl`. The first close's
figure matches its event; the second close's comes from this unit's `re_arm_history`, because
`events.jsonl` has no event for it. The first judge figure comes from the `judged` event.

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
| T09 | 0.75 | 0.46 | 62% | 1 |
| Substantive total | 17.75 | 6.04 | 34% | 12 |
| G1-CLOSE, first close | 5.00 (all closes) | 1.57 | — | 1 |
| G1-CLOSE, second close | — | 1.46 | — | 1 |
| G1-CLOSE, third close | — | not yet recorded | — | in progress |
| Units total | 22.75 | 9.06 recorded | 40% so far | 14 recorded |
| First close's judge | not planned per unit | 0.32 | — | 1 |
| Second close's judge | not planned per unit | never written | — | not recorded |

`PLAN.md` `planned_cost_usd` is 22.75, equal to the sum of the units. The gate budget is 26.00.
Recorded spend with the one recorded judge is 9.39. The second close's judge cost, the third
close and its judge are not in that figure. The three closes had one planned figure of 5.00
between them and had spent 3.02 before the third.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: two registry checks failed on T03 and T04 code, which T05 could not edit |
| T07 first | `blocked` | null | `agent_reported_blocked`: drafting defect, a criterion named a missing test module |

The other ten recorded implementation attempts passed with `failure_class: null`. The two red
broad runs are gate-level events, not unit attempts: `tests` was classed `tests` and `coverage`
`other` (`no_gate_marker`).

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`. The operator's judge-edit acknowledgment covers driver paths, not this
list.

1. **Added:** unit frontmatter `runs_tests:`. A non-string value or list item fails lint and the
   unit's parse.
2. **Added:** gate `narrow_selection.changed_path_map`, a list of `{paths, tests}` entries. This
   close replaced its fragment to drop the "Known limit" sentence.
3. **Added:** gate `narrow_selection.always`.
4. **Added:** `selection` on per-attempt `gate_result` events.
5. **Changed:** the fallback note names unmapped paths.
6. **Added:** `specfuse run --show-narrow <WU-ID>`; the dispatch prompt and verification skill
   tell sessions to run it.
7. **Changed:** per-attempt verification and `--show-narrow` report a `verification.yml` the
   parser rejects as a CONFIGURATION ERROR instead of raising (T09; new fragment in this close).

## Notes for the human reviewer

- **Decide whether the parse-failure message is enough.** It does not name the gate. If it must,
  that is a small repair in `unparsable_verification_error`, or clause 6 can be amended to say
  that a parse failure names the file and line.
- `FOLLOW-UPS.md` was left as the second close wrote it, so it still says one entry is open. It is
  not among this unit's permitted surfaces when the advisory verdict is `met`. This section and
  Measurements hold the re-run result. #3652 and #3653 were not touched on GitHub by this close.
- **The broad `tests` gate has little room under its 900 s cap.** It passed at 517, 657 and 547 s
  and hit the cap twice on a tree that then passed. The recorded failure signature for a timeout
  pointed at a passing test. Neither is part of this feature, and neither is filed.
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
- **The installed CLI.** T09's summary says the `specfuse` on PATH rejects `--show-narrow`; this
  close ran the checkout's module and did not recheck the installed one.
- **Why two broad runs were slow enough to time out.**
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
