# Retrospective — FEAT-LOOP-2026-0254, project-declared test selection

## Gate 1

## Verdict

`met` (advisory). This is the seventh close. T13 repairs the one defect the sixth close's judge
found (#3660): `--show-narrow` now prints the string `_run_gate` hands the shell. One unit
criterion, T10#1, stays `unverified`: its comment half passes, its `git diff` half cannot be run
here. On a parse failure the CONFIGURATION ERROR does not name the gate (clause 6, reading stated
below).

## Measurements

"Fresh" means run in this seventh close. A line marked with an earlier close is quoted from it and
was not re-run. No git command was typed. Tests and probes ran git inside temporary repositories,
`--show-narrow` runs git on this checkout, and `tests.test_changed_file_test_selection` reads its
`HEAD`. Scripts and logs of this close lived under `$TMPDIR`. This close edited no file under
`specfuse/`, `scripts/` or `tests/`.

carried forward: 48 criteria, re-measured: 5

The five are T10#1 and T13's four. T13's are recorded `pass` in `GATE-01-CRITERIA.md`. T10#1
stays `unverified`.

### feature_oracle: PASS

Fresh. `python3 -m unittest tests.test_declared_test_selection -v -b`: exit 0, `Ran 42 tests`,
`OK`. `grep -nE "skip(Test|If|Unless)?\b|cfg=" tests/test_declared_test_selection.py`: exit 1, no
output. `python3 -m unittest tests.test_changed_file_test_selection
tests.test_scaffold_data_in_sync tests.test_miniyaml_equivalence tests.test_narrow_fallback_warning
-b`: exit 0, `Ran 25 tests`, `OK`.

### Clause 7 with `{feature_dir}` (#3660)

All fresh. The baseline is the driver build pinned when T13 started (tree `ee672fc6…`), which
holds no `_gate_shell_command`.

| Check | Result |
|---|---|
| `diff -r` of that build's `specfuse/loop` against this tree | only `loop.py` differs: the new helper, its call in `_run_gate`, its call in `show_narrow` |
| T13's new test on a temp copy with the old `loop.py` (imports confirmed to resolve to the copy) | `TestShowNarrow`: `Ran 3`, `FAILED (failures=1)`; `test_preview_substitutes_the_feature_dir` printed the literal `{feature_dir}` |
| `TestShowNarrow` on this tree | exit 0, 3 tests ok |
| `python3 $TMPDIR/probe_fd.py` | exit 0, three shapes, below |
| the same probe on the old-`loop.py` copy | `Ran 3`, `FAILED (failures=3)` |
| `python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0254/T13` on this repository | exit 0, printed `tests: python3 -m unittest tests.test_caller_check_ratchet tests.test_declared_test_selection tests.test_pin_marker_spawn_sites -v -b` |
| size and modification time of the feature folder's files and `.git/index`, around that run | unchanged |

The probe subclasses `TestShowNarrow`: temporary repository, real `.specfuse/verification.yml`,
stub runner. Each case calls `loop.main()` and then `verify()` on the same tree, and requires exit
0, a passing `verify()`, and a printed line equal to `tests: ` plus the recorded command. The
shapes were: a narrowed command using `{feature_dir}`; a fallback whose full `command` uses it
twice; and the bare unit id `T01` with `--feature`. On the real repository run, this gate uses no
placeholder, and the printed command was not compared with a `verify()` run.

By reading: `_gate_shell_command` performs the substitution and `normalize_interpreter`, in the
order `_run_gate` did before. On Windows `_run_gate` passes that string to Git-Bash `-c`; Windows
was not run.

T13's four-module command (criterion 4), with `HOME` under `$TMPDIR`: exit 0, `Ran 53 tests`,
`OK`. Criterion 2: both older preview tests pass; the shared helper gained a defaulted `gates=`
argument. Their old text was not diffed.

### T10#1

Fresh: the loader one-liner prints `python3 -m unittest {selected_test_modules} -v -b`, exit 0, and
the comment at `.specfuse/verification.yml` still names `produces:`, `runs_tests:`,
`changed_path_map`, `always`, the fallback and `--show-narrow` (grep). **The `git diff` check that
no non-comment line changed was not run** (git barred; the third to sixth closes found no stand-in
baseline for this file).

### Earlier re-measured criteria (sixth close, not re-run)

| Criterion | Check (sixth close) | Result |
|---|---|---|
| T10#1 live config comment | read of the comment lines naming the union and preview; the loader one-liner | the comment names `produces:`, `runs_tests:`, `changed_path_map`, `always`, both fallbacks and `--show-narrow`; the loader prints `python3 -m unittest {selected_test_modules} -v -b`, exit 0. **The `git diff` check that no non-comment line changed was not run** (git barred; no pre-T10 copy of the file was found in the checkout, and the pinned builds hold only the package) |
| T12#1 grep | the command as written | exit 1 |
| T12#2 only the docstring changed | substitute for the criterion's command, which spawns `git show`: see below | same apart from the module docstring and the line number it shifts |
| T12#3 test module | `HOME=$TMPDIR/h python3 -m unittest tests.test_tiered_verification_e2e -b` | exit 0, `Ran 5 tests`, `OK`. The first run, with the real `HOME`, exited 1 with 5 errors: the driver's preflight got `PermissionError` creating a directory under the session directory in `HOME`, which the sandbox denies |

**T12#2 method.** The baseline is a bytecode cache left in `tests/__pycache__` by an earlier
pytest run (`cpython-314-pytest-9.1.1`). Its header records a source of 14388 bytes dated
2026-09-08, and it holds the old docstring; the 3.10 cache header records the same date and size.
The current source (14574 bytes) was compiled with Python 3.14.6 and compared with it.

- 18 nested code objects on each side. One differs, `TieredVerificationIntegration`, and in it
  the only differing instruction argument of 35 non-code ones is `LOAD_SMALL_INT` 107 against
  110. The class now starts on line 110, three lines lower, as the longer docstring predicts.
- The module-level instruction diff shows only removals of the imports pytest's rewriter adds
  (its helper names were filtered out; the residue is their `LOAD` and `IMPORT_FROM` lines).
- Positive control: with one string constant in `write_feature` flipped, `write_feature` is also
  reported as differing.
- A text diff of the cached and current docstrings changes only the one `narrow_command` passage.

Limits: bytecode does not show comments, and the baseline is the cached source, not `HEAD`.

### Follow-up re-run conditions

Fresh. The one open entry was #3660 (`T04#2`); its command now exits 0 (table above).
`FOLLOW-UPS.md` lists no open entry.

Earlier entries, re-run fresh: the two #3658 greps, the two #3654 greps for the stale wording and
the #3659 grep each exit 1. `grep -rn "its \`produces:\` entries under"` over `tests`, `specfuse`,
`docs`, `plugins`, `.specfuse` rules, templates, skills and both verification files (Python,
Markdown, YAML and example files) exits 1. `python3 -m specfuse.loop.changelog_fragments check`
exits 0, and `grep -c "Known limit"` is 0 in all seven fragments (#3652). `cmp` of `_miniyaml.py`
against the pre-T13 build exits 0; the pre-feature build the fifth close compared against is no
longer on disk. The #3652 and #3653 probes are the fifth close's; their tests pass inside the
oracle run.

### #3659 re-run conditions (sixth close, not re-run)

| Condition | Check | Result |
|---|---|---|
| option 1: clause 8 amended with a dated decision | read of `GATE-01.md` clause 8 and `PLAN.md` decision 9b (2026-11-30) | present; the clause 8 searches below find no counterexample |
| option 2: grep | `grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py` | exit 1 |
| option 2: docstring names the union | read through the text diff above | names `produces:`, `runs_tests:`, changed paths, `changed_path_map`, `always` and `--show-narrow` |
| option 2: only the docstring changes | T12#2 above | holds, within the limits stated |
| option 2: no other present-tense statement | sentence sweep of comments and docstrings in `tests/`, `scripts/`, `.specfuse/scripts/`, plus clause 8's sweep | hits only in `tests/`: a harness note, a Maven scenario, a note on past behaviour (#3539), a `produces:` amendment rule and one assertion message for its own scenario. None states the rule |
| option 2: clause 9 amended | read of `GATE-01.md` clause 9 and decision 9b | docstring-only edits allowed |

### Clause 6: what the parse-failure message names

Fifth close; the package files it rests on pass the tests above. For the five shapes the parser
rejects, the message names `.specfuse/verification.yml`, the line and the parser's reason, **not
the gate**. The plain-name mapping, which loads, also names `gate 'tests'`. The parser raises
before there is a gate object to name. This close reads clause 6's "the gate and the entry" as
applying to shape checks on a file that loads. The third close stated the same reading, and its
judge's two findings did not include clause 6.

### Clause 8: prose surfaces, as decision 9b names them

Sixth close. Since then, the `diff` above shows the package changed only in T13's three hunks,
whose one new docstring does not describe the selection. The wide grep above is fresh; the full
sweep below was not re-run.

301 files scanned: everything in `specfuse/` (including shipped data), `docs`, `plugins`,
`.specfuse` rules, rules-local, templates, skills, scripts, top-level config and Markdown, root
Markdown and `scripts/`. Excluded as dated records: `CHANGELOG.md`, `LEARNINGS.md`, both roadmap
files, feature folders. `.json` files were not read.

1. Sentences (Python comments, docstrings and longer string literals; text and config comments
   elsewhere) holding `produces` with a selection word and no new-source term: none states the
   old rule. In `loop.py`, `select_narrow_test_modules` says it is "the `produces:` half of the
   narrow selection only". `narrow_fallback_note` describes a Maven scenario naming `produces:`
   as the cause of a fallback. The other hits are about other uses of `produces:` or "fallback".
2. Sentences that name a new-source term and also say "only": one in each methodology copy, and
   it states the union.
3. A grep for wordings without the word `produces` ("declared test", "own tests", "scoped to the
   unit"): one hit needs a reading. The docstring of `attempt_changed_source_lines` says "This
   function only ever narrows what a WU's own tests already declare; it must never be the thing
   that crashes verification." It explains why a git failure degrades to "nothing changed", and
   does not say which sources make up the selection. Not counted. The other hits are about
   callers' own tests, test roots, or the `produces:` half inside a description of the union.
4. `grep -rn "its \`produces:\` entries under"` over `tests`, `specfuse`, `docs`, `plugins`,
   `.specfuse` rules, templates, skills and both verification files: exit 1.

The four documents clause 8 names: `runs_tests`, `changed_path_map`, `always` and `show-narrow`
each occur in the example, the verification skill and `docs/methodology.md`; the dispatch prompt
(`PROMPT_PREAMBLE`) names all four. `cmp` exits 0 for the three mirror pairs.
`TestShippedExampleLoads` passes inside the oracle run.

Two wordings are incomplete, though neither says the selection is `produces:` only: the dispatch
prompt, the methodology sentence and the example's summary omit changed paths under
`test_roots` selecting themselves.

### Control: the pre-existing test's old call against the pre-feature driver

Fourth close, not re-run. T11 changed only docstrings (T11#3). In a temporary copy carrying the
pre-feature pinned `specfuse/loop/*.py`, the one edited
call in `tests/test_changed_file_test_selection.py` was reverted to
`loop.resolve_narrow_test_selection(...)`. `diff` showed only those two lines differ from the
current file. Run from the checkout with imports resolving to the copy (printed paths confirm it):
exit 0, `Ran 5 tests`, `OK`. A first run from inside the copy, which is not a git repository,
exited 1 (`git rev-parse HEAD` failed in two tests, and a third returned no selection); that run
says nothing about the code.

On the current tree the file passes as it is: it is part of the fresh 22-test run above. Fresh
read: line 191 calls `loop.resolve_narrow_selection`, and lines 194 and 203 expect
`["tests.test_declared", "tests.test_from_map"]` and
`python3 -m unittest tests.test_declared tests.test_from_map`.

### Control: the default selection, old driver against new

Fifth close, not re-run. One script ran `resolve_narrow_command` and `narrow_fallback_note` on the pre-feature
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
- `python3 -m specfuse.loop.changelog_fragments check`: exit 0 (run again in the seventh close, exit 0).

### Broad run (the driver's, not re-run here)

`events.jsonl` records the latest `broad_run_result` at 13:11:04Z on 2026-11-30, after T13, with
`ok: true`, and `GATE-01.md` shows `ok: true`, `failing: []`. The newest full `tests` log
(`tests-20261130T130926950628Z.log`) ends `Ran 5323 tests in 529.154s`, `OK (skipped=4)`. This
unit did not run the full suite or any broad-tier gate.

Nine broad runs are recorded: seven green, and two red at 05:54:56Z and 06:12:29Z on 2026-11-29,
after T09. In both red runs `tests` recorded about 900 s against `GATE_TIMEOUT_SECONDS = 900`
(second-hand from the third close, which read the logs as timeouts; the cause of the slowness was
not established).

### Narrowed and fallback attempts (AC2)

T04's counting command was to be in its RESULT notes. This feature folder does not hold it, so
the command below is the first close's reconstruction. Run fresh, exit 0.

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
| T12 | narrowed | `produces:` and `runs_tests:` both named the tiered-verification module |
| T13 | narrowed | `produces:` named the oracle module; `runs_tests:` added the two registry-check modules |

**Baseline: 9 narrowed, 1 fallback, of 10 recorded.** Seven had a `produces:` item (T12 and T13
also had `runs_tests:`) and two narrowed from `runs_tests:` alone. This repository declares no map, so
`changed_path_map` and `always` contributed nothing. The one fallback was an empty selection.

The gate has 16 implementation attempts with an outcome. Six have no `selection`: T01-T04 ran on a
driver pinned before the feature, and the first attempts of T05 and T07 ended `blocked` before
any driver verify. T10 and T13 each also had an earlier session with no outcome event.

## Definition of done, clause by clause

Tests are in `tests/test_declared_test_selection.py`. No `unittest.skip` survives in it.

| Clause | Result | Proved by |
|---|---|---|
| 1 defaults unchanged | proven | `TestDefaultsUnchanged`; the old-against-new comparison (fresh) |
| 2 `runs_tests:` | proven | `TestRunsTests`, `TestRunsTestsDeliverableChecks`; the union-removed mutation (second close); T10's live attempt |
| 3 `changed_path_map` and `always` | proven | `TestChangedPathMap`, from a real file |
| 4 firing rate | proven on fixtures | `TestFiringRateReplay`, from a real file, with its one-entry-removed control; two mutations (second close) |
| 5 recorded | proven | `TestSelectionRecorded`; the nine live events above |
| 6 configuration errors | proven, under the reading stated above | `TestRunsTestsConfigErrors`, `TestConfigErrors`, `TestUnparsableMapIsAConfigError`; the twelve probe results. On a parse failure the gate is not named |
| 7 preview | proven on macOS | `TestShowNarrow`, including `test_preview_substitutes_the_feature_dir`; the three-shape probe and its old-code control; the fresh real CLI run for T13; the fifth close's real CLI run on a broken file |
| 8 documented | met, on the surfaces decision 9b names | `TestShippedExampleLoads`; the searches above (keyword-based) |
| 9 nothing else changes | met under decisions 9a and 9b | next section; the driver's broad run |

**One reading to review in clause 3.** The clause says each changed path under `test_roots`
selects itself. The code does so only for a file that exists and that `format` can render. A
deleted test, or a non-test under `test_roots` that matches no entry, forces the full command
(`test_a_deleted_test_file_with_no_entry_falls_back`,
`test_non_test_under_test_roots_with_no_entry_falls_back`). This errs toward running more.

## Pre-existing tests changed

Two files.

**`tests/test_tiered_verification_e2e.py`, changed by T12.** A docstring-only edit that decision 9b
allows (#3659): the module docstring described the selection as `produces:` entries only. No
assertion was removed or weakened; the T12#2 comparison above shows no code change. One wording
note: the new text lists "changed paths under `test_roots`" without saying that this needs a
declared `changed_path_map`.

**`tests/test_changed_file_test_selection.py`, changed by T04H.** This is the call-site edit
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

Fresh: `find tests -type f -newer PLAN.baseline.json` (bytecode excluded) lists those two files
and `tests/test_declared_test_selection.py`, which is new in this feature; T06-T08 rewrote some
of its own cases for the entry shape, T09 added one class of three tests, and T13 added one test
and a defaulted `gates=` argument to a helper in it. T10 and T11 changed no test. This check reads modification times, so it would not show a deleted file.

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
first time, the broad run was clean, and the fifth close found the test docstring (#3659); its judge
agreed. The operator scoped clause 8 and widened clause 9 (decision 9b) and added T12, which
passed first time. The broad run was clean. The sixth close wrote an advisory `met`; its judge
lowered it on clause 7 (#3660): the preview printed `{feature_dir}` unsubstituted. No clause
changed. T13 has one earlier session with no outcome event (its commit subject calls it a stopped
attempt; the cause is not established here), then passed. The broad run was clean, and this is the
seventh close.

## Cost analysis

Implementation and close figures come from `attempt_outcome.cost_usd` in `events.jsonl`, except
the second close's, which comes from this unit's `re_arm_history` because `events.jsonl` has no
event for it. Judge figures come from the four `judged` events.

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
| T12 | 0.25 | 0.17 | 68% | 1 |
| T13 | 0.75 | 0.33 | 44% | 1, plus one session with no recorded cost |
| Substantive total | 20.25 | 6.88 | 34% | 16 |
| G1-CLOSE, first close | 6.50 (all closes) | 1.57 | - | 1 |
| G1-CLOSE, second close | - | 1.46 | - | 1 |
| G1-CLOSE, third close | - | 1.84 | - | 1 |
| G1-CLOSE, fourth close | - | 1.96 | - | 2 (`zero_token_skip` at 0.00, then passed) |
| G1-CLOSE, fifth close | - | 1.91 | - | 1 |
| G1-CLOSE, sixth close | - | 1.95 | - | 1 |
| G1-CLOSE, this attempt | - | not yet recorded | - | in progress |
| All closes so far | 6.50 | 10.68 | 164% | 7 |
| Units total | 26.75 | 17.56 recorded | 66% so far | 23 recorded |
| First close's judge | not planned per unit | 0.32 | - | 1 |
| Second close's judge | not planned per unit | never written | - | not recorded |
| Third close's judge | not planned per unit | 0.77 | - | 1 |
| Fourth close's judge | not planned per unit | 0.63 | - | 1 |
| Fifth close's judge | not planned per unit | 0.43 | - | 1 |
| Sixth close's judge | not planned per unit | 0.84 | - | 1 |

`PLAN.md` `planned_cost_usd` is 26.75, equal to the sum of the units. `GATE-01.md`
`cost_budget_usd` is still 26.00. Recorded spend with the five recorded judges is 20.56. It leaves
out the second close's judge, the T10 and T13 sessions with no outcome, this attempt and its judge.
The closes have passed their one planned figure, and cost more than the fourteen substantive units
together. The second close's figure comes from this unit's `re_arm_history`; the seven-close sum
matches its `cumulative_cost_usd`.

### Failure-class breakdown

| Attempt | Outcome | `failure_class` | Cause |
|---|---|---|---|
| T05 first | `blocked` | null | `agent_reported_blocked`: two registry checks failed on T03 and T04 code, which T05 could not edit |
| T07 first | `blocked` | null | `agent_reported_blocked`: drafting defect, a criterion named a missing test module |
| T10, earlier session | no outcome event | not recorded | WU-10's body says the session ended while waiting on a background command |
| T13, earlier session | no outcome event | not recorded | not established |
| G1-CLOSE, fourth close first session | `zero_token_skip` | null | not established |

The other fourteen recorded implementation attempts passed with `failure_class: null`. The two red
broad runs are gate-level events, not unit attempts: `tests` was classed `tests` and `coverage`
`other` (`no_gate_marker`).

## Consumer-visible contract changes

Pending human acknowledgment. Each item has a `changelog.d/` fragment tracing to
`FEAT-LOOP-2026-0254`, written with `changelog_fragments add` by the earlier closes. This close
added none: T13 fixes `--show-narrow` before any release carries it, and item 6's fragment already
describes the fixed behaviour. The operator's judge-edit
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

- **Check T10's comment-only claim.** The loop could not: it needs git, which sessions may not
  run. Run `git diff main -- .specfuse/verification.yml` and confirm only comment lines changed.
- **Decide whether the parse-failure message is enough** for clause 6. It does not name the gate.
- **The gate budget is below the plan.** `cost_budget_usd` is 26.00 and `planned_cost_usd` is
  26.75 since T13. Recorded spend, 20.56, is under both.
- **The broad `tests` gate has a 900 s cap.** Recorded green runs include 669 s and 587 s, and two
  runs hit the cap. Not part of this feature, and not filed.
- **Some wording omits or over-states self-selection.** Several surfaces omit that changed paths
  under `test_roots` select themselves; `verify()`'s docstring and T12's new docstring list it
  without saying it needs a declared `changed_path_map`.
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
- **T12's comparison against `HEAD`, and its comments.** A bytecode cache stood in for `HEAD`.
- **Prose outside the searched surfaces and word patterns.** The clause 8 searches are
  keyword-based, so a restatement of the rule in other words could be missed.
- **The installed CLI.** T09's summary says the `specfuse` on PATH rejects `--show-narrow`; this
  close did not try it there and ran the checkout's module.
- **Why two broad runs were slow enough to time out, and why the fourth close's first session
  ended with no tokens.**
- **Windows.** All runs were on macOS.

## Lessons

Staged in `LEARNINGS-pending.md`.
