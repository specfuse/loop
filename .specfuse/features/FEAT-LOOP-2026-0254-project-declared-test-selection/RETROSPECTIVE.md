# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`not_met` (advisory; the judge concludes). The selection logic works when its configuration is
handed to `verify()` as a Python dict. It cannot be configured as designed from a real
`.specfuse/verification.yml`: the loader rejects any `changed_path_map` key containing `/`, `.`
or `*`. The shipped commented example fails to load once uncommented. Separately,
`runs_tests: [3]` passes the unit's parse. Both are in `FOLLOW-UPS.md`.

## Measurements

Everything here ran fresh in this close unless a line says otherwise. No git command was typed.
Tests ran git inside their own temporary repositories. Probes and mutated copies lived under
`$TMPDIR`. No file under `specfuse/` or `scripts/` was edited.

carried forward: 0 criteria, re-measured: 24

### feature_oracle: PASS

`python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 35 tests`, `OK`.
`grep -nE "skip(Test|If|Unless)?\b" tests/test_declared_test_selection.py`: no output, exit 1.

**The oracle does not cover the real configuration file for path keys.** `TestChangedPathMap`,
`TestFiringRateReplay`, `TestSelectionRecorded` and `TestConfigErrors` pass `cfg` to `verify()`
as a dict. The one class that writes a real `verification.yml` with a map, `TestShowNarrow`,
uses the key `src`.

### Real-file probe: `changed_path_map` through `load_verification()`

The commented `changed_path_map` block was taken from `.specfuse/verification.yml.example`,
uncommented under a `tests` gate in a temporary `verification.yml`, and read with
`loop.load_verification()` from this tree. Exit 1:

```
MiniYAMLError: line 8: unsupported key '"src/main/resources/specfuse-generator/csharp/**"' — keys must match [A-Za-z_][A-Za-z0-9_-]*
```

| Map written to a real file | Result |
|---|---|
| `"src/main/**":` (quoted) | `MiniYAMLError`, unsupported key |
| `src/main/**:` (unquoted) | `MiniYAMLError`, unsupported key |
| `src/main: []` | `MiniYAMLError`, unsupported key |
| `"docs/**": []` and `docs/**: []` | `MiniYAMLError`, unsupported key |
| `"*.md": []` | `MiniYAMLError`, unsupported key |
| `pom.xml: []` | `MiniYAMLError`, unsupported key |
| `changed_path_map: {"docs/**": []}` | `MiniYAMLError`, flow mappings unsupported |
| `src:` with a list, `docs: []`, plus `always:` | loads |

The rule is `_VALID_KEY_RE` in `specfuse/loop/_miniyaml.py`. The error comes from parsing the
whole file, so it is not the `CONFIGURATION ERROR` shape. The example as shipped (block still
commented) loads. `PROGRESS.md` shows T04's summary already said "shipped YAML parser cannot
express path-like changed_path_map keys". No later unit's criteria picked that up.

### Probe: `runs_tests` values that are not lists of strings

A temporary unit file per value, read by `lint_plan.wu_frontmatter_errors` and `loop.load_wu`.

| Frontmatter value | Lint | `load_wu` |
|---|---|---|
| `3` | error naming `runs_tests` | raises, naming `runs_tests` |
| list holding `3` | error naming `runs_tests` | **accepts**, `['3']` |
| list holding `true` | error naming `runs_tests` | **accepts**, `['True']` |
| list holding a mapping `a: b` | error naming `runs_tests` | **accepts**, `["{'a': 'b'}"]` |

For the list cases the lint message ends `got 'list'`, which does not say that an item is wrong.

### Control: the default selection, old driver against new

One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature pinned
build (tree `2516eb89…`, the first `driver_build_pinned`; its `loop.py` has no `runs_tests` or
`changed_path_map` text) and on this tree. Eight cases: default, Maven and Gradle shapes, each
selecting and empty, plus a duplicated `produces:` entry and no `produces:`. The two JSON
outputs are byte-identical (`cmp` exit 0). No absent-key escalation trigger fired.

### Control: the oracle against the pre-feature driver

The current test file against a temporary copy carrying the pre-feature package:
`Ran 35 tests`, `FAILED (failures=28, errors=6)` (counts include subtests). `TestRunsTests`
alone: `Ran 5 tests`, `FAILED (failures=3, errors=1)`. This shows the module red before the
feature. It does not show each class red at its own unit's dispatch.

### Controls: mutations in temporary copies of the tree

| Edit made to the copy | Tests run | Result |
|---|---|---|
| `runs_tests:` union removed | `TestRunsTests` | `Ran 5`, `FAILED (failures=3)` |
| "changed test selects itself" removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=1)` |
| feature-folder exclusion removed | `TestFiringRateReplay` | `Ran 2`, `FAILED (failures=6)` |

The replay's paired control, `test_with_one_key_removed_its_row_falls_back`, passes in the
oracle run. With keys present, no replay row fell back in the dict-config replay.

### Unit-named and documentation modules

- The modules named by T01 to T04H, plus `tests.test_scaffold_data_in_sync`, with `HOME` under
  `$TMPDIR`: exit 0, `Ran 132 tests`, `OK`. This includes `test_caller_check_ratchet` and
  `test_pin_marker_spawn_sites`.
- Every module under `tests/` that matches `verification.yml.example`, `methodology.md` or
  `verification/SKILL.md`: `Ran 297 tests`, `FAILED (failures=2)` in the sandbox. Both were
  installed-wheel tests whose `pip` could not fetch `setuptools`
  (`SSLCertVerificationError('OSStatus -26276')`). Those two, re-run alone outside the
  sandbox: `Ran 2 tests`, `OK`.
- `grep -rn "resolve_narrow_test_selection" specfuse tests --include='*.py'`: no output, exit 1.
- The obsolete-sentence grep from T05 AC1: six hits. Five use "`produces:` list" for other
  rules (autonomy stop classes, work-unit authoring, the deliverable diff). One is the
  docstring of `select_narrow_test_modules`, a code comment.
- `grep -c` finds `runs_tests` and `changed_path_map` in all four canonical files. `cmp` exits
  0 for the three canonical and mirror pairs. `scripts/sync-scaffold.sh` itself was not run.
- This close did not run the full suite.
- `python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0254/T01` on this repository:
  exit 0, printed `tests: python3 -m unittest tests.test_declared_test_selection -v -b`. For
  `G1-CLOSE` it printed nothing, exit 0 (`plannext` has no `narrow_command`). The installed
  `specfuse run` rejects `--show-narrow` as an unrecognized argument.
- `python3 -m specfuse.loop.changelog_fragments check`: exit 0.

### Broad run (the driver's, not re-run here)

`GATE-01.md` records `broad_run.ok: true`, `failing: []` at 01:41:36Z, and `events.jsonl` has
`gate_result` events with `phase: broad`, all `ok: true`, including `tests` (517.1 s) and
`coverage`. `find specfuse tests scripts docs -type f -newer` a marker stamped at that time,
leaving out `__pycache__`, lists nothing. This unit's dispatch bars it from the broad tier.

### Narrowed and fallback attempts (AC2)

T04's RESULT notes, where its counting command was to be given, are not in the feature folder
or in the `events.jsonl` fields searched. This close used the command below, so it is a
reconstruction and not T04's text.

```
python3 -c 'import json,sys; [print(e["correlation_id"], p["gate"], "narrowed" if p["selection"]["narrowed"] else "fallback", p["selection"]) for e in map(json.loads, open(sys.argv[1])) if e["event_type"]=="gate_result" and (p:=e["payload"]).get("phase")=="attempt" and "selection" in p]' .specfuse/features/FEAT-LOOP-2026-0254-project-declared-test-selection/events.jsonl
```

| Attempt | Result | Why |
|---|---|---|
| T04H attempt 1 | narrowed | `produces:` named `tests.test_changed_file_test_selection`; `tests` took 0.4 s |
| T05 re-armed attempt 1 | fallback | no test path in `produces:`, no `runs_tests:`, no map; `unmapped` empty; `tests` took 687.2 s |

**Baseline: 1 narrowed, 1 fallback, of 2 recorded.** This is not all of the gate's attempts.
T01 to T04 ran on the pre-feature pinned driver, so their `gate_result` events carry no
`selection`. T05's first attempt ended `blocked` before any driver verify. This repository
declares no map, so the fallback is the empty-selection kind and no unmapped path caused it.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by, or why not |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged` (two tests); the old-against-new comparison |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation |
| 3 `changed_path_map` and `always` | **not met** | `TestChangedPathMap` proves the rules on dict config. A real file cannot hold a key with `/`, `.` or `*` |
| 4 firing rate | **not met** | `TestFiringRateReplay` passes on dict config. Its map, and `"docs/**": []`, cannot be written in a `verification.yml` |
| 5 recorded | proven | `TestSelectionRecorded` (four tests); the live T04H and T05 events |
| 6 configuration errors | **not met** | `TestRunsTestsConfigErrors` and `TestConfigErrors` pass. A list with a non-string item still parses, and a path key gives `MiniYAMLError`, not a `CONFIGURATION ERROR` |
| 7 preview | proven | `TestShowNarrow` (two tests, real file with key `src`); the live preview of T01 |
| 8 documented | proven on the text, with a defect | the greps above. The example the text describes does not load (clause 3) |
| 9 nothing else changes | proven, with one named edit | next section; the driver's broad run |

Clauses 3 and 4 open with the definition of done's own condition, "in temporary repositories
with a `verification.yml`". That is why dict-only proof does not satisfy them.

**One reading to review in clause 3.** The clause says each changed path under `test_roots`
selects itself. The code does so only for a file that exists and that `format` can render. A
deleted test, or a non-test under `test_roots` that matches no key, forces the full command
(`test_a_deleted_test_file_with_no_key_falls_back`,
`test_non_test_under_test_roots_with_no_key_falls_back`). This errs toward running more.

## Pre-existing tests changed

One file: `tests/test_changed_file_test_selection.py`, changed by T04H. T04H removed
`resolve_narrow_test_selection`, a one-line wrapper that T04 had left with no caller outside
tests, which `test_caller_check_ratchet` rejects. The test that called it now reads
`loop.resolve_narrow_selection(...).modules`. Its current assertion expects
`["tests.test_declared", "tests.test_from_map"]`. The old file text was not diffed here (no
git), so "no assertion weakened" rests on that assertion and on T04H AC3. This edit was forced
by a removed function, not by new report text, so it is outside the one kind of edit clause 9
names.

The attempts' `files_touched` name no other pre-existing test, and `find tests -type f -newer`
a marker stamped at the first dispatch lists only that file and the new oracle module.

## What happened

T01 to T04 each passed on the first attempt. T05 then blocked: its `tests` selection was
empty, so it ran the full suite, which showed two registry checks broken by T03 and T04 code.
The operator chose a hygiene unit, T04H, and re-armed T05. Both passed, and the broad run was
clean. The driver stopped on `judge_editing_terminal`, as `PLAN.md` decision 8 expected. The
operator acknowledged it and re-armed this close.

## Cost analysis

Actual figures come from `attempt_outcome.cost_usd` in `events.jsonl`.

| Unit | Planned USD | Actual USD | Actual / planned | Attempts |
|---|---|---|---|---|
| T01 | 2.50 | 0.51 | 21% | 1 |
| T02 | 2.00 | 0.56 | 28% | 1 |
| T03 | 3.00 | 0.64 | 21% | 1 |
| T04 | 2.50 | 0.81 | 32% | 1 |
| T04H | 1.00 | 0.31 | 31% | 1 |
| T05 | 2.00 | 1.35 | 68% | 2 (0.77 blocked, 0.59 passed) |
| Substantive total | 13.00 | 4.18 | 32% | 7 |
| G1-CLOSE (and its judge) | 5.00 | not yet recorded | — | in progress |
| Units total | 18.00 | 4.18 recorded | 23% so far | — |

`PLAN.md` `planned_cost_usd` is 17.00. The units sum to 18.00 because T04H (1.00) was added
after the plan was written. The gate budget is 21.00. The judge-editing stop before this close
recorded 0.00 cost and 0 attempts (`re_arm_history`).

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: `test_caller_check_ratchet` and `test_pin_marker_spawn_sites` failed on T03 and T04 code, which T05 could not edit |

The other six attempts passed with `failure_class: null`.

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a new `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`. The operator's judge-edit acknowledgment covers driver paths, not this
list.

1. **Added:** unit frontmatter `runs_tests:`.
2. **Added:** gate `narrow_selection.changed_path_map`. Its fragment states the key limit.
3. **Added:** gate `narrow_selection.always`.
4. **Added:** `selection` on per-attempt `gate_result` events.
5. **Changed:** the fallback note names unmapped paths.
6. **Added:** `specfuse run --show-narrow <WU-ID>`, and the dispatch prompt and verification
   skill now tell sessions to run it.

If the key limit is fixed before release, edit fragment 2 to drop that sentence.

## Notes for the human reviewer

- **Do not run the post-merge checklist yet.** Its generator line needs the #3562 map, which
  cannot be written today.
- A project that uncomments the shipped example gets a parse error for the whole
  `verification.yml`.
- From the code, untested: under the default `python_module` format, a changed helper module
  under `tests/` selects itself even though it holds no tests.

## What the loop did NOT verify

- **Wall-clock savings and fallback rate on a real non-Python project.** Only fixtures and
  stub runners ran. See `PLAN.md` "Post-merge checklist", first line, which depends on the
  first follow-up.
- **Real `mvn`, `gradle` or `dotnet` acceptance of the rendered selection.** No build tool
  ran. The checklist's second line covers `dotnet test --filter` only. Maven and Gradle need
  the same check, so add it to the first line's generator run (Maven) and file a follow-up for
  Gradle.
- **Whether sessions actually run `--show-narrow`.** The prompt and skill say to. No session
  transcript was checked, and the installed CLI does not accept the flag until a release
  carries it. See the checklist's second line for the command match; session uptake needs a
  follow-up once released.
- **Pathspec matching for #3562's map as read from a file.** Blocked by the first follow-up.
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
