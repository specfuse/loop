<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0267, a gate the sandbox or environment refuses is "could not run"

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All five clauses hold on the current tree: each has a test
class that asserts it, no skip survives, and no probe or reading showed the code contradicting a
clause. The mutation probes found one proof gap with correct code, and a live probe and a reading
found two more. `GATE-01.md` says a gap like that is a follow-up and does not by itself make the verdict
`not_met`, so they are in `FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
scripts lived under `$TMPDIR` and were removed; no source or test file in the checkout was edited.
This session ran no git command that writes; the head commit `439d3e36` was read from `.git/`.

carried forward: 0 criteria, re-measured: 13

`GATE-01-CRITERIA.md` carries seventeen criteria (T01#1 to T04#3), all `unverified` when the close
began and none carried from an earlier attempt. Thirteen were re-measured here and are now `pass`
(each a `narrow` oracle, recorded in the file with the head sha). The four "red first" criteria
(T01#1, T02#1, T03#1, T04#1) ask that a test fail on the old tree; this session did not run the old
tree, so they stay `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_could_not_run -v -b`, unsandboxed: exit 0, `Ran 18 tests`, `OK`, no
skips. That module covers clauses 1 to 5 except the docs half of clause 5, which
`tests/test_could_not_run_docs.py` covers.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_could_not_run_docs tests.test_attempt_outcome_contract tests.test_could_not_run -v -b`, unsandboxed | exit 0, `Ran 27 tests`, `OK` |
| the eight classes of `tests.test_could_not_run`, one command each (`OutcomeTest`, `NotChargedTest`, `BriefTest`, `CatalogueTest`, `ProjectMarkerTest`, `EvidenceTest`, `BroadRunTest`, `NoRetryMachineryTest`) | each exit 0, `OK` (3, 1, 1, 3, 4, 2, 2, 2 tests) |
| `python3 -m unittest tests.test_cost_tracking tests.test_human_work_unit tests.test_gate_broad_run tests.test_rearm_close_broad_run tests.test_baseline_probe tests.test_baseline_escalation_message tests.test_lazy_baseline_e2e tests.test_red_baseline_never_reused tests.test_scaffold_data_in_sync -b` | exit 0, `Ran 60 tests`, `OK` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|@skip\|skipTest\|expectedFailure" tests/test_could_not_run.py tests/test_could_not_run_docs.py` | exit 1, no match: no skip survives; the `OK` lines above carry no `skipped=` |
| `cmp docs/methodology.md specfuse/loop/data/docs/methodology.md` | exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid"; three `WARN:` lines that T01 to T03 declare no `produces_driver_helper` |
| `python3 -m specfuse.loop.changelog_fragments check` after the three entries below | exit 0 |
| `python3 -m tests.test_could_not_run` (the module as a script) | `Ran 14 tests`, `OK`: four of the 18 do not run that way (follow-up 3) |
| live probe: `loop.run()` on the fixture feature with `verification.yml` carrying `{pattern: "(unclosed", class: sandbox}` and a `listen EPERM` gate failure | `run()` raises `ValueError: verification.yml defaults.environment_markers[0] pattern '(unclosed' does not compile ...` instead of returning (follow-up 1) |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run (`GATE-01.md` `broad_run`, `events.jsonl`, 22:15 UTC) reports
`ok: true` with no failing gate. The 21:43 broad run before it failed (`tests` with 2 failures,
`coverage` with no gate marker); commit `ef8363c6` (register the `could_not_run` outcome and the
gate-level site in two older tests) fixed it and the re-run came back clean.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, outcome and class | `OutcomeTest` (`test_listen_eperm_is_could_not_run_sandbox`, `test_ordinary_assertion_failure_is_still_failed`, `test_detector_ignores_a_marker_in_a_passing_gate`) in `tests/test_could_not_run.py` | yes. `listen EPERM` gives `could_not_run` / `sandbox`; an assertion error stays `failed` / `tests`. The passing-gate case is asserted on the detector only: a passing gate never reaches the failure branch, so there is no run-level case to write. |
| 2, not charged, not retried | `NotChargedTest`, `NoRetryMachineryTest` | yes. `attempts` 0, `blocked_human`, one dispatch with `max_attempts: 3`, `rc` 1, one `human_escalation` of reason `could_not_run`, no `spinning_detected`; the baseline probe, re-plan and spin check are patched to raise and are not called. A control shows the spin check does run for `failed`. All fixtures start at `attempts: 0` (see "did NOT verify"). |
| 3, the brief | `BriefTest` | yes. The printed halt and the event `message` say "could not run: tests, listen EPERM", quote the `Error: listen EPERM ...` line, say "outside the sandbox" and give a `--feature FEAT-...` command line. |
| 4, markers and evidence | `CatalogueTest` (twelve positive cases, five near-misses, the command line not searched), `ProjectMarkerTest`, `EvidenceTest` | yes. Every marker in the clause has a positive case; project markers apply with their class and win over a built-in on the same output; the event carries `gate`, `command`, `marker` and a one-line `output`. Gap: project markers are not tested on the broad-run path (follow-up 2). |
| 5, broad run, contract, config validation | `BroadRunTest`; `CouldNotRunDocs` (`tests/test_could_not_run_docs.py`); `tests/test_attempt_outcome_contract.py` | yes. A refused broad gate halts with reason `could_not_run` and the brief; an ordinary red gate is still `broad_run_gate_failure`; the doc names the terms and the packaged copy is identical; the contract test binds the table row. `ProjectMarkerTest.test_malformed_entry_raises_naming_it` covers the five malformed shapes and `test_no_key_behaves_as_before` the absent key. Gap: that validation only runs when a gate fails (follow-up 1). |

### Mutation probe

One text substitution each in a copy of the tree, then five modules (`tests.test_could_not_run`,
`tests.test_could_not_run_docs`, `tests.test_attempt_outcome_contract`,
`tests.test_brief_covers_every_unit_escalation`, `tests.test_guard_refusal_failure_class`). The
unmodified copy was green first, and a no-op replacement ("control") survived, as it must. A run
that did not finish in 90 seconds was stopped and is listed as "hung".

| Substitution | Result |
|---|---|
| attempt charged: `attempts` set to `attempt`, not `attempt - 1` | caught |
| unit status set to `pending`, not `blocked_human` | caught by a hang (the driver dispatches the unit again; no assertion failed) |
| escalation reason renamed | caught |
| halt replaced by `continue` | caught |
| brief without the matching line | caught |
| brief without "outside the sandbox" | caught |
| brief without the re-run command | caught |
| brief "could not run:" reworded | caught |
| project markers tried after the built-ins | caught |
| project marker class forced to `sandbox` | caught |
| `ECONNREFUSED` class set to `sandbox` | caught |
| Docker-daemon class set to `sandbox` | caught |
| `listen EPERM` class set to `environment` | caught |
| bind/mkdir/mktemp class set to `environment` | caught |
| localhost connection-refused class set to `sandbox` | caught |
| `::1` branch removed from connection-refused | caught |
| `127.0.0.1` removed from connection-refused | caught |
| `localhost` removed from connection-refused (first alternative) | caught |
| `mktemp` removed from the verbs | caught |
| `mkdir` removed from the verbs | caught |
| `bind` removed from the verbs | caught |
| `EACCES` removed from both alternatives | caught |
| `EACCES` removed from the second alternative only | caught |
| `ECONNREFUSED` pattern disabled | caught |
| `Cannot connect to the Docker daemon` pattern disabled | caught |
| `listen EPERM` pattern disabled | caught |
| passing gate sections scanned | caught |
| command (`$ `) line searched | caught |
| output not folded to one line | caught |
| output trimmed to 20 characters | caught |
| event without `command` | caught |
| event without `gate` | caught |
| outcome without `failure_class` | caught |
| gate name forced to `unknown` | caught |
| escalation without the brief as `message` | caught |
| project entry with no `pattern` accepted | caught |
| project entry with a bad `class` accepted | caught |
| non-compiling pattern swallowed | caught |
| non-mapping entry skipped silently | caught |
| broad run: the evidence not attached to the failing entry | caught |
| broad run: reason renamed to `broad_run_gate_failure` | caught |
| broad run: the plain red-gate brief used | caught |
| doc: outcome-table row removed | caught |
| doc: `defaults.environment_markers` sentence removed | caught |
| doc: `sandbox` removed from the table row | caught |
| doc: class definitions removed | caught |
| doc: `ECONNREFUSED` removed from the catalogue paragraph | caught |
| doc: packaged copy made different | caught |
| the `REPLAN_OPTION_SCOPE` entry for `could_not_run` removed | survives; no clause names it and no `could_not_run` path reaches the re-plan table, so not a gap |
| escalation payload `attempts` set to `attempt`, not `attempt - 1` | survives; the clause is about the unit's `attempts`, which is asserted and was caught above, so not a gap |
| broad run: `detect_could_not_run(g["report"], None)`, so no project markers | **survives (gap, follow-up 2)** |

For the last row the unmodified code is correct: `run_gate_broad_set(feature_dir, cfg)` passes
`cfg` to the detector, as read in `loop.py`.

## What the loop did NOT verify

- A real sandbox refusal on a consumer (`PLAN.md`'s post-merge checklist): in the consumer project
  from #3870, a run started inside the sandbox on a unit whose test runner binds loopback should
  halt with "could not run: tests, ..." and no charged attempt, and the same unit run outside the
  sandbox should pass after a re-arm. Every test here stubs the gate output; none needs a real
  sandbox, and none starts a real gate that is refused. It cannot be observed before merge.
- That the markers match what real tools print. The catalogue was tested against strings written
  for the tests (a Node `listen EPERM`, a Go-style `dial tcp`, a Docker client line). The wording of
  other runners, languages and operating systems was not sampled, and the near-miss list is five
  cases.
- That the printed re-run command works. `BriefTest` checks its shape (`--feature FEAT-...` at the
  start of a line); nothing ran it outside the sandbox.
- What a person does next. The unit stays `blocked_human` with `escalation_reason: could_not_run`;
  the path from there (a re-arm, then the unit running again) was not exercised, and neither was
  FEAT-LOOP-2026-0268's reading of the `gate`, `command`, `marker` and `output` fields.
- A unit that already has attempts. Every fixture starts at `attempts: 0` and fails on its first
  attempt, so `attempt - 1` and a literal `0` are not told apart, and neither is a later attempt of
  a retried unit. Not probed.
- The parallel-batch dispatch path. This close read the serial failure branch of `run()` and the
  broad-run branch; whether a refused gate in a parallel batch reaches the same code was not read.
- That the "red" half of each "red first" criterion held (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All added or changed; one changelog entry each in `changelog.d/`, tracing to
`FEAT-LOOP-2026-0267` and citing #3870.

1. The attempt outcome `could_not_run`, the failure classes `sandbox` and `environment`, and the
   `attempt_outcome` fields `gate`, `command`, `marker` and `output` (added). Written in
   `docs/methodology.md`'s outcome table and the extras table.
2. `defaults.environment_markers` in `.specfuse/verification.yml`: a list of `{pattern, class}`;
   a malformed entry raises a `ValueError` naming it (added).
3. The halt: a failing gate, or a failing broad run, whose output matches a marker is no longer a
   charged attempt or a red gate. The attempt is given back, the unit is `blocked_human`, nothing
   retries it, and the run returns 1 with a `human_escalation` of reason `could_not_run` and the
   "could not run: <gate>, <marker>" brief (changed).

**Upgrade effect to read before release.** A gate that failed for any reason and printed
`ECONNREFUSED` (to any host, not only a local one), a refused connection to localhost, `listen
EPERM`, or the Docker-daemon line now halts the run for a person instead of using the unit's
remaining attempts. A real defect that shows up as one of those lines (code that dials the wrong
local port) is read as the environment's fault and is not retried. Nothing changes for a gate
whose failing output has none of the markers, or for a `verification.yml` without the key.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The four producing units cost $1.78 against $23.00 planned for them; the feature's plan total is
$30.00 (`planned_cost_usd` in `PLAN.md`), the arm predicate's baseline planned total was $28.00,
and the gate's `cost_budget_usd` is $36.00. All four units passed on attempt 1, so no
re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $7.00 | $0.7099 | 1 |
| T02 | $6.00 | $0.3802 | 1 |
| T03 | $6.00 | $0.5034 | 1 |
| T04 | $4.00 | $0.1855 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the four units | $23.00 | $1.7790 | |

- Spend is 7.7% of the four units' plan and 5.9% of the feature's. The plan over-allocated. The
  arm predicate's projection of $6.78 (`arm_predicate_evaluated`, 21:43 UTC) was closer than the
  $28.00 baseline, and the $56.00 cap was not near.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work this session did (reading the diff, the two test
  modules and the close rules, about 60 probe runs of five modules, one live probe, three changelog
  entries) is small; the figure is not measured.
- What `events.jsonl` does not price: the two broad runs (21:43 failed, 22:15 clean) and the
  `ef8363c6` fix between them were driver and operator work, with no `cost_usd`. The judge session
  has not run and is not priced either.
- Off-plan signal: one broad-run failure (`broad_run_gate_failure`, 21:43) and one
  `judge_editing_terminal` escalation (22:15, acknowledged by the operator before this close
  dispatched). The first came from two older tests that enumerate every outcome and every
  gate-level site and did not yet know `could_not_run`; the second was predicted in `PLAN.md`
  decision 8.

### Failure-class breakdown

No attempt failed: `events.jsonl` has four `attempt_outcome` events, all `passed` on attempt 1. The
one failure was the 21:43 broad run: `tests` (class `tests`, signature `(failures=2,`) and
`coverage` (class `other`, signature `no_gate_marker`), both cleared by `ef8363c6`.
