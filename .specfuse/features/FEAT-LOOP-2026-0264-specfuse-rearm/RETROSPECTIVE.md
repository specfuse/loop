<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0264, `specfuse rearm`: one tested command applies every re-arm rule, and `/unblock-wu` calls it

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All six clauses hold on the current tree: each has a test
class that asserts it, no skip survives in `tests/test_rearm_*.py`, and no probe or reading showed the
code contradicting a clause. The mutation probes found two proof gaps with correct code and a reading
found two more; `GATE-01.md` says a gap like that is a follow-up and does not by itself make the
verdict `not_met`, so all four are in `FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
script lived under `$TMPDIR` and were removed; no source or test file in the checkout was edited.
This session ran no git command that writes; the head commit `aae154b8` is the tree measured.

carried forward: 0 criteria, re-measured: 15

`GATE-01-CRITERIA.md` carries twenty criteria (T01#1 to T05#4), all `unverified` when the close
began and none carried from an earlier attempt. Fifteen were re-measured here, each with the `narrow`
oracle named in its entry, and are now `pass` at `aae154b8`. The five "red first" criteria (T01#1,
T02#1, T03#1, T04#1, T05#1) ask that a test fail on the tree before the unit; this session did not
run the old tree, so they stay `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_rearm_oracle -v -b`: exit 0, `Ran 5 tests`, `OK`, no skips. By
`GATE-01.md`'s own note this module holds clause 1 only (`RearmEndToEnd`, `RearmResolvesIds`); the
clauses after it are asserted in their own modules (table below).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_rearm_oracle tests.test_rearm_refusals tests.test_rearm_close_gate tests.test_rearm_unsandboxed tests.test_rearm_skill_docs tests.test_judge_path_registry -b` | exit 0, `Ran 49 tests`, `OK` |
| the fifteen class-level oracles in `GATE-01-CRITERIA.md`, one command each | each exit 0, `OK` |
| `python3 -m unittest tests.test_rearm_close_broad_run tests.test_rearm_clears_close_verdict tests.test_rearm_clears_stale_criteria_state -b`, unsandboxed | exit 0, `Ran 11 tests`, `OK`. Sandboxed, `test_rearm_close_broad_run` errors (2) on `PermissionError` creating the session-env preflight probe directory: the sandbox, not the code. |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|skipTest" tests/test_rearm_*.py` | exit 1, no match: no skip survives; no `OK` line above carries `skipped=` |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid"; one `WARN:` that T02 produces `tests/test_rearm_oracle.py`, which its Do-not-touch names (ambiguous scope; the arm-time commit `0877168c` reworded T03's boundary the same way) |
| `diff plugins/specfuse/skills/unblock-wu/SKILL.md .specfuse/skills/unblock-wu/SKILL.md` | identical |
| `git grep` on `main` for `re_arm_override`, `reproduced_signature`, `unsandboxed_rationale`, `failure_evidence`, `answer_ref`, `re_arm_history` | each already in `loop.py` or `answer_refs.py` on `main`: the command writes no new frontmatter key; it emits no event (`rearm.py` has no emit call) |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run (`GATE-01.md` `broad_run`; `events.jsonl` `broad_run_result`,
2026-12-29 02:55 UTC) reports `ok: true`, `failing: []`, 1438 s. It ran at a tree that differs from
`aae154b8` only by driver chore commits (the judge-surface acknowledgment and build pin).

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, re-arm in one write | `RearmEndToEnd` (`test_blocked_unit_is_rearmed`, `test_second_rearm_appends`), `RearmResolvesIds` (`test_bare_id_with_feature`, `test_initiative_id`, `test_unknown_id_exits_1`) in `tests/test_rearm_oracle.py` | yes. Status, attempts, `re_arm_count`, one new history entry with all six fields and the reason verbatim, the body unchanged, stdout ending in `resume_command_for`'s command, existing history lines byte-identical including `prior_status: done`, three id forms, unknown id exit 1 naming `T99`. Gaps: "written once" and "every other frontmatter line unchanged" are not asserted (follow-up 2). |
| 2, refusals and dry run | `Refusals`, `Spinning`, `DryRun` in `tests/test_rearm_refusals.py` | yes. Empty, whitespace, `type: human` (message names `/unblock-wu <id> --done --evidence`), `pending` and `done`-implementation units refused with every file byte-identical; the spinning unit refused without a flag; `--reproduced` writes `reproduced_signature` equal to the signature and `rearm_reproduction_gate` returns `(True, "")`; `--override` writes `re_arm_override: true` likewise; the two flags are exclusive and refused on a non-spinning unit; `--dry-run` prints the six tokens and changes nothing. Gap: "prints why" is asserted for three of the refusals only (follow-up 3). |
| 3, close, gate, lint | `CloseVerdict`, `GateReopen`, `LintAfterRearm` in `tests/test_rearm_close_gate.py` | yes. A `done` close and a `blocked_human` `close-intermediate` lose `verdict`; an `awaiting_review` gate becomes `open` and an `open` gate file is byte-identical; a clean fixture exits 0 ending in the resume command; a fixture with a lint error exits 1, prints the error and "was written", and prints no resume command. |
| 4, unsandboxed, multi-line, optional fields | `Unsandboxed`, `MultilineReason`, `OptionalFields` in `tests/test_rearm_unsandboxed.py` | yes. `unsandboxed`, `unsandboxed_rationale` and the history `reason` hold the same string and `load_wu` accepts the unit; a missing, blank or lone `--rationale` and `--reason` beside `--unsandboxed` are refused unchanged; a three-line reason (one line with `: `, one starting `#`) reads back byte-equal and the feature lints clean; `--answer-ref` is written and a malformed one refused unchanged; `failure_evidence` is copied from a `could_not_run` event and absent after a `failed` one. |
| 5, skill and docs | `SkillCallsCommand`, `SkillKeepsRules`, `DocsNameCommand` in `tests/test_rearm_skill_docs.py` | yes. Both skill copies identical and containing the command, `--reason`, `--unsandboxed --rationale`, `--reproduced`, `--override`; the retired "perform ONE frontmatter write" is gone; the four kept rules present; both docs name the command and match their packaged copies. Reading the skill: stale sentence, see follow-up 4. |
| 6, additive | `tests/test_judge_path_registry.py` (`test_no_module_is_unclassified`, registry entry `rearm.py` in `arm_eval.py`); the driver's broad run | yes. `rearm.py` is classified; no event type or frontmatter key is added (grep row above); the broad run, which lints the existing feature folders, was clean. |

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/` and `tests/`), then four modules
(`test_rearm_oracle`, `test_rearm_refusals`, `test_rearm_close_gate`, `test_rearm_unsandboxed`). The
unmodified copy was green first.

| Substitution | Result |
|---|---|
| a close's `verdict:` not removed | caught (3 failures) |
| `re_arm_count` bumped by 2 | caught |
| `attempts` not zeroed | caught |
| `type: human` not refused | caught |
| `done` close not re-armable | caught (7 failures) |
| `reproduced_signature` written blank | caught |
| gate never reopened | caught |
| history entry without `prior_duration_seconds` | caught |
| lint error exits 0 | caught |
| multi-line reason always `\|+` | caught |
| new history entry inserted first | caught |
| `--dry-run` writes | caught |
| `unsandboxed_rationale` differs from the history reason | caught |
| empty reason accepted | caught |
| reason altered (capitalised) | caught |
| `failure_evidence` copied for any outcome | caught |
| `--answer-ref` unvalidated | caught |
| `--unsandboxed` with `--reason` accepted | caught |
| body gets an extra trailing newline | caught |
| resume command not printed | caught |
| bare `T01` id not resolved | caught |
| another top-level frontmatter line (`duration_seconds`) dropped from the unit | **survives (gap, follow-up 2)** |
| the file written twice | **survives (gap, follow-up 2)**; the second write is identical, so only a count of writes can see it |

For both survivors the unmodified code is correct: `_plan` copies every line of the block it does not
set, and `rearm` calls `write_text` once.

## What the loop did NOT verify

- `specfuse rearm` through the umbrella's dispatch (`PLAN.md` A1, post-merge checklist). This repo
  ships `python3 -m specfuse.loop.rearm`; every test starts that module. Nothing here ran the
  umbrella's `specfuse` entry point, whose `DELEGATED_COMMANDS` entry does not exist yet, and `specfuse
  rearm` will not work until the umbrella release that carries it.
- A real halted unit re-armed through `/unblock-wu` and dispatched by the driver. The skill's text
  was checked for the command and its flags; no session followed it, and no test starts the driver
  on a unit the command re-armed to see `re_arm_dispatched` carry the reason. The nearest evidence is
  this feature's own T02 and T03, re-armed by hand in this run (`events.jsonl`, 2026-12-29 00:09 and
  02:27 UTC), before the command was finished.
- That the skill's prose, read by an agent, produces the right command lines for `w` (the
  ` (carried <saved_ref>)` suffix) and for a spinning unit's `y` and `o` answers. The tests assert the
  flags appear in the file, not how they are combined.
- The `done` re-arm of a close against a real judge-lowered `not_met` close (the #3837 case). The
  fixtures use a `done` close with `verdict: not_met`, not one the driver wrote.
- That the failure the gate-1 entry halt was caused by (the sandboxed shell renaming a venv symlink,
  commit `c8a4b9e2`) cannot recur; it is this repo's known sandbox hazard, not this feature's.
- Concurrency: nothing guards a driver running while the command writes the same unit file.
- The five "red first" criteria (see Measurements) and the full broad tier in this session.

## Consumer-visible contract changes

All added; one changelog entry in `changelog.d/`, tracing to `FEAT-LOOP-2026-0264` and citing #3837
(`changelog.d/FEAT-LOOP-2026-0264-new-command-python3-m-specfuse-loop-rear.md`, class `added`).

1. The command `python3 -m specfuse.loop.rearm <WU-ID> --reason "<text>"`, with the flags
   `--feature`, `--dry-run`, `--reproduced`, `--override`, `--answer-ref` and the variant
   `--unsandboxed --rationale "<text>"` (added). No console script and no `specfuse rearm` yet
   (A1).
2. Its refusals (exit 2, nothing written): an empty or whitespace-only reason, a `type: human`
   unit, a status outside `blocked_human` (any non-human type) and `done` (a `close` or
   `close-intermediate`), a spinning-escalated unit without `--reproduced` or `--override`, a flag on
   a unit that is not spinning-escalated, `--reproduced` with `--override`, a malformed `--answer-ref`,
   and `--unsandboxed` without or with the wrong text flag (added). Exit 1 when the feature fails
   lint after the write; the re-arm stays written.
3. `/unblock-wu` (both copies) runs the command for `r`, `w` and `u` instead of describing a hand
   edit of the frontmatter (changed). `docs/methodology.md` and `docs/skills.md` name it.

**Upgrade effect to read before release.** A `done` `close` or `close-intermediate` is now
re-armable (it was not in the skill's wording), and its `verdict:` is removed in the same write. A
consumer who hand-edits a re-arm gets no new check; nothing changes for one who does not run the
command.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The five producing units cost $2.7504 against $15.00 planned for them; the feature's plan total is
$20.00 (`planned_cost_usd` in `PLAN.md`), the arm predicate projected $16.10 (`arm_predicate_evaluated`,
2026-12-28 22:57 UTC), and the gate's `cost_budget_usd` is $25.00. Sums are the `attempt_outcome.cost_usd`
values in `events.jsonl`; the attempt number restarts at 1 after a re-arm, so T02 has two attempt-1
rows and T03 has two attempt-2 rows.

| Unit | Planned | Spent | Attempts (outcomes) |
|---|---|---|---|
| T01 | $4.50 | $0.3871 | 1 (passed) |
| T02 | $3.00 | $0.6955 | 3 (failed $0.2082, blocked $0.2574, passed $0.2299) |
| T03 | $3.00 | $1.0283 | 4 (failed $0.2354, blocked $0.3483, `produces_not_in_diff` $0.3241, passed $0.1205) |
| T04 | $2.50 | $0.3770 | 1 (passed) |
| T05 | $2.00 | $0.2626 | 1 (passed) |
| Total of the five units | $15.00 | $2.7504 | |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |

- Spend is 18.3% of the five units' plan and 13.8% of the feature's. The plan over-allocated; the
  arm predicate's $16.10 and the $40.00 cap were not near.
- T02 and T03 took 63% of the spend (3 and 4 sessions) for the two units that carried the plan's
  hardest edges (refusals; lint-after-write). Their budgets were not exceeded: $0.70 of $3.00 and
  $1.03 of $3.00.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work (reading the diff, the five test modules and the
  close rules, 23 probe runs of four modules, fifteen class oracles, one changelog entry) is small;
  the figure is not measured.
- What `events.jsonl` does not price: the broad run (1438 s) and the waits for an operator's re-arm
  (T02 blocked 23:35 and re-armed 00:09 UTC; T03 blocked 00:42 and re-armed 02:27). The judge session has
  not run.
- Off-plan signal: one `preexisting_gate_failure` halt, two `agent_reported_blocked` escalations, one
  `produces_not_in_diff` guard refusal, two operator re-arms and one `judge_editing_terminal`
  escalation (acknowledged by the operator before this close dispatched; predicted in `PLAN.md`
  decision 10).

### Failure-class breakdown

| Event (UTC) | Unit | Class | Cause |
|---|---|---|---|
| 12-28 22:30 | T02 | `other`, signature `FAIL: test_second_rearm_appends` | T02's new refusal of a `done` implementation unit broke T01's frozen test, whose fixture was a `done` implementation unit. Plan sequencing defect: T01's fixture and T02's criterion 2 contradict each other. The agent blocked on it (23:35), the operator re-armed it ("done really means closed...") and the fixture became a `close` unit. |
| 12-28 22:57 | gate 1 | `preexisting_gate_failure`, `tests` (errors=1) and `coverage` | Environment: a sandboxed shell renamed a venv symlink under `.git/specfuse-tmp` during the baseline run (commit `c8a4b9e2`); the gate was reopened. |
| 12-29 00:11 | T03 | `tests`, `(failures=1)` | The lint-after-write criterion made `lint_plan.lint` run in every successful re-arm in T01 and T02's frozen test modules, whose fixtures were not lint-clean. Same plan-sequencing defect as the first: a later unit's rule invalidated an earlier unit's fixtures. Blocked at 00:42; the operator re-armed ("lint always run and it provides realistic tests"). |
| 12-29 02:28 | T03 | `produces_not_in_diff` (`test_rearm_refusals.py`) | The re-armed attempt did not change a file its `produces:` names; the driver refused it and the next attempt (33 s) passed. |

Both plan defects have one shape: a unit's new behaviour changed what an earlier unit's frozen tests
needed from their fixtures. Neither was a code defect, and both ended in an operator re-arm, the
step this feature automates.
