<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0261, the judge takes the driver's passing live `feature_oracle`

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All five clauses hold on the current tree: each has a test
class that asserts it, no skip survives, and no probe or reading showed the code contradicting a
clause. The mutation probes did find four proof gaps with correct code. `GATE-01.md` says a gap
like that is a follow-up and does not by itself make the verdict `not_met`, so they are in
`FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, unless a line says otherwise. Probe scripts and the mutated copy of the
tree lived under `$TMPDIR`; no source or test file in the checkout was edited. No git command was
run by this session except read-only `git show` and `git diff` against `main` to read the change;
the head commit `f72ae155` was read from `.git/`.

carried forward: 0 criteria, re-measured: 12

`GATE-01-CRITERIA.md` carries twelve criteria (T01#1 to T04#3), all `unverified`. None was carried
from an earlier attempt. The four "red, then green" criteria (T01#1 to T04#1) were re-measured
only for their passing half; that each test failed before the change was not re-run, and they stay
`unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_judge_driver_oracle -v -b`: exit 0, `Ran 3 tests`, `OK`, no skips.
That module covers clause 1 only (the record reaching the prompt and `judge_close`); clauses 2 to 5
are covered by the module table below.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_judge_driver_oracle tests.test_judge_driver_oracle_conditions tests.test_judge_driver_oracle_event tests.test_gate_oracle_env_lint -v -b`, unsandboxed | exit 0, `Ran 29 tests`, `OK` |
| the same four modules with `-v`, output piped through `grep -ci skip` | `0` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|@skip\|skipTest\|expectedFailure"` over `tests/test_judge_driver_oracle*.py` and `tests/test_gate_oracle_env_lint.py` | exit 1, no match: no skip survives |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid" |
| `python3 -m specfuse.loop.changelog_fragments check` after the four entries below | exit 0 |
| `render_judge_prompt` from `main`'s `judge.py` against this tree's, both with no record, on two bundles | byte-identical both times (clause 2, read directly) |
| `loop.verify()` on a scratch gate with `feature_oracle: "true"` and `oracle_env: macos_local`, then `_driver_oracle_record` | `last_gate_results` entry has `command`, `exit_code: 0`, `tree_key`; record is trusted (`None` reason) |
| the same with `feature_oracle: "exit 1"` | `exit_code: 1`; `_driver_oracle_record` returns `(None, 'oracle_failed')` |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-23 16:20 (`GATE-01.md` `broad_run`, `events.jsonl`)
reports `ok: true` with no failing gate. The 15:42 broad run before it failed (`tests` with 25
failures, `coverage` with no gate marker); commit `08a475fd` (undo `JudgeClosePathCase` patches
newest first) fixed it and the re-run came back clean.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, a trusted record reaches the judge | `RecordInPromptTest`, `JudgeCloseCarriesRecordTest` (`tests/test_judge_driver_oracle.py`); `PromptUnchangedWhenUntrustedTest.test_trusted_has_record`, `DecideTest`, `TreeKeyTest` (`tests/test_judge_driver_oracle_conditions.py`) | yes. The prompt carries the command, `exit 0`, the environment, the tree key, the "take that run as the evidence" rule and the `settled_by_driver_record:` instruction. Gap: the code that writes the record in `verify()` has no test (follow-up 1). |
| 2, anything else is today's prompt | `NoRecordPromptUnchangedTest` (`tests/test_judge_driver_oracle.py`); `PromptUnchangedWhenUntrustedTest` (five reasons), `DecideTest.test_first_failing_wins` (`tests/test_judge_driver_oracle_conditions.py`) | yes. Byte-identity with `main`'s prompt held when read directly, but no test compares against `main`'s text: `NoRecordPromptUnchangedTest` strips the two inserted blocks from its own output (follow-up 2). |
| 3, verdict handling unchanged | `LoweringTest`, `VerdictUnchangedTest` (`tests/test_judge_driver_oracle_conditions.py`) | yes. `not_met` lowers a `met` close with and without a trusted record; `met` agrees; the parse accepts the `settled_by_driver_record:` line (list, empty, absent). |
| 4, the event records it | `TrustedPayloadTest`, `UntrustedPayloadTest` (all five reasons), `EarlyReturnUnchangedTest` (`tests/test_judge_driver_oracle_event.py`) | yes. `judge_disabled` and an unresolvable gate start emit neither field. |
| 5, declared and documented | `OracleEnvTypeTest`, `LiveOracleWarnTest`, `DocsTest` (`tests/test_gate_oracle_env_lint.py`) | yes. Gaps: the check's wiring into plan lint and two of the four warned tokens are not tested (follow-ups 3 and 4). `DocsTest` asserts that `oracle_env` appears in the template, not that its line is commented. |

### Mutation probe

One text substitution each in a copy of the tree, then the four test modules (29 tests). The
unmodified copy was green first, and a no-op replacement ("control") survived, as it must.

| Substitution | Result |
|---|---|
| the environment check in `decide_driver_oracle` removed | caught |
| `github_actions_ci` added to the trusted set | caught |
| the tree-key comparison dropped | caught |
| a failed run no longer refuses trust | caught |
| the "take that run as the evidence" wording changed | caught |
| the `settled_by_driver_record:` instruction reworded | caught |
| exit code omitted from the record section | caught |
| tree key omitted from the record section | caught |
| the no-record early return removed | caught |
| bundle built with `driver_oracle=None` | caught |
| event `trusted` forced `true` | caught |
| event `reason` forced `None` | caught |
| `settled_by_driver_record` not copied into the event | caught |
| `.specfuse/` not excluded from the tree key | caught |
| `oracle_env` read as always `macos_local` | caught |
| run `ok` forced `True` | caught |
| the `feature_oracle` entry lookup in `last_gate_results` disabled | caught |
| gate `oracle_env` type check removed | caught |
| `[]` no longer stripped from the `settled_by_driver_record:` value | survives; the clause asks for a list of criteria, not that form, so not a gap |
| the rule's number `7` changed to `6` | survives; the clause does not name it, so not a gap |
| `verify()` records `exit_code: 0` whatever the oracle returned | **survives (gap, follow-up 1)** |
| `verify()` records a wrong `command` | **survives (gap, follow-up 1)** |
| `verify()` records nothing on the `feature_oracle` entry | **survives (gap, follow-up 1)** |
| `verify()` records a constant `tree_key` | **survives (gap, follow-up 1)** |
| the prompt's unrelated wording changed | not probed; read directly instead (follow-up 2) |
| `lint_gate_oracle_env` not called from `_lint_impl` | **survives (gap, follow-up 3)** |
| `127.0.0.1` removed from the warn pattern | **survives (gap, follow-up 4)** |
| `docker` removed from the warn pattern | **survives (gap, follow-up 4)** |

For the `verify()` row the unmodified code is correct: the live probe in the table above shows the
entry carrying the oracle's real command, exit code and tree key, for a pass and for a failure.

## What the loop did NOT verify

- A real judge session given a trusted record. Every test asserts the prompt, or stubs the runner
  and returns a canned result block; none starts `claude`. Whether a real judge, told to take the
  driver's run as the evidence, does so, lists the right criteria on `settled_by_driver_record:`,
  and answers `met`, was not observed. The judge here will be the first session to read the
  record, and this close does not know what it will do with it.
- The post-merge check on the #3768 consumer (`PLAN.md`'s checklist): set `oracle_env: macos_local`
  on that gate and re-run a judged close; the judge should answer `met` naming the driver's record
  and the `judged` event should show `driver_oracle.trusted: true`. It cannot be observed before
  merge and was not run.
- That the judge's sandbox really lacks `macos_local` and `linux_docker`. The trusted set is fixed
  in code on #3768's account of the sandbox; `PLAN.md` decision 2 chose not to probe it, and nothing
  here did.
- The record's tree key against a real dirty tree through the whole path. `TreeKeyTest` exercises
  `_working_tree_key` on a scratch git repo; the `judge_close` tests stub it. This close read it
  live once, in a clean checkout of this branch, where it matched the broad run's tree. A working
  tree with uncommitted tracked changes on a real close attempt was not measured, and an untracked
  file's effect on the key was not tested either way.
- That the "red" half of each "red, then green" criterion held (see Measurements).
- The `verify()` path that writes the record, by any test (follow-up 1); read here, and run once
  by hand.
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All added or changed; one changelog entry each in `changelog.d/`, tracing to
`FEAT-LOOP-2026-0261` and citing #3768.

1. The gate `oracle_env` key in `GATE-NN.md` frontmatter (added).
2. The terminal judge takes a passing live oracle's record on the exact tree, when the gate declares
   `macos_local` or `linux_docker`; its prompt carries the record and asks for a
   `settled_by_driver_record:` line (changed). Every other close sees today's prompt.
3. The `judged` event's `driver_oracle` and `settled_by_driver_record` fields (added).
4. Plan lint's `oracle_env` check: an `ERROR:` for a bad type and a `WARN:` for a local-stack
   oracle with no `oracle_env` (added).

**Upgrade effect to read before release.** The warn in item 4 prints for any existing gate whose
`feature_oracle` names `localhost`, `127.0.0.1`, `docker` or `curl` and has no `oracle_env`; it does
not fail lint. Nothing else changes for a gate that declares no `oracle_env`.

No separate acknowledgment of this final list is recorded.

## Cost analysis

The four producing units cost $1.33 against $16.00 planned for them; the feature's plan total is
$21.00 (`planned_cost_usd` in `PLAN.md`) and the gate's `cost_budget_usd` is $25.00. All four
units passed on attempt 1, so no re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $5.00 | $0.2995 | 1 |
| T02 | $4.50 | $0.4750 | 1 |
| T03 | $3.00 | $0.3022 | 1 |
| T04 | $3.50 | $0.2510 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the four units | $16.00 | $1.3276 | |

- Spend is 8% of the four units' plan and 6% of the feature's. The plan over-allocated. The arm
  predicate's projection of $6.33 (`arm_predicate_evaluated`, 15:42) was closer than the $21.00
  total, and the $42.00 cap was not near.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work this session did (reading five source files and
  four test modules, 29 probe runs, one live probe, four changelog entries) is small; the figure is
  not measured.
- What `events.jsonl` does not price: the two broad runs (15:42 failed, 16:20 clean) and the
  `08a475fd` fix between them were driver and operator work, and the `events.jsonl` shows no
  `cost_usd` for them. The judge session has not run and is not priced either.
- Off-plan signal: one broad-run failure (`broad_run_gate_failure`, 15:42) and one
  `judge_editing_terminal` escalation (16:20, acknowledged by the operator before this close
  dispatched). The first came from test pollution in `JudgeClosePathCase`, not from the feature's
  code; the second was predicted in `PLAN.md` decision 8.
