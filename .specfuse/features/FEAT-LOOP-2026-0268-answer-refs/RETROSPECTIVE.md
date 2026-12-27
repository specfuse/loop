<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0268, human-only loop fields name the orchestrator's recorded answer

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All five clauses hold on the current tree: each has a test
class that asserts it, no skip fired or is declared with `unittest.skip`, and no probe or reading
showed the code contradicting a clause. The mutation probes found five proof gaps with correct code
(a substitution that breaks the clause wording while every test stays green). `GATE-01.md` says a
gap like that is a follow-up and does not by itself make the verdict `not_met`, so they are in
`FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
scripts lived under `$TMPDIR`; no source or test file in the checkout was edited, and this session
ran no git command that writes. The head commit `b4525d58` was read from `.git/`; the working tree
differs from it only by this close's own files (this folder's bookkeeping and the three
`changelog.d/` fragments).

carried forward: 0 criteria, re-measured: 15

`GATE-01-CRITERIA.md` carries nineteen criteria (T01#1 to T04#4), all `unverified` when the close
began and none carried from an earlier attempt. Fifteen were re-measured here and are now `pass`
(each a `narrow` oracle, recorded in the file with the head sha and `attempt: 1`). The four "red
first" criteria (T01#1, T02#1, T03#1, T04#1) ask that a test fail on the old tree; this session did
not run the old tree, so they stay `unverified`.

### feature_oracle: PASS

`python3 -m unittest tests.test_answer_refs -v -b`, unsandboxed: exit 0, `Ran 43 tests`, `OK`, no
skips. That module covers clauses 1 to 4; clause 5 is covered by `tests/test_answer_refs_docs.py`
and `tests/test_judge_path_registry.py`.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_answer_refs_docs tests.test_judge_path_registry -b` | exit 0, `Ran 16 tests`, `OK` |
| `python3 -m unittest tests.test_answer_refs tests.test_judge_path_registry -b` (T01#4) | exit 0, `Ran 55 tests`, `OK` |
| `python3 -m unittest tests.test_answer_refs_docs tests.test_answer_refs tests.test_skills_vendored_in_sync tests.test_scaffold_data_in_sync -b` (T04#4) | exit 0, `Ran 55 tests`, `OK` |
| `python3 -m unittest tests.test_lint_plan_contract_fields tests.test_lint_plan_errors tests.test_lint_plan_next_draft -b` | exit 0, `Ran 35 tests`, `OK` (T01#4 names `tests.test_lint_plan` "if present"; that module does not exist, so `python3 -m unittest tests.test_lint_plan` fails with `ModuleNotFoundError`, which is the "not present" case) |
| each of the nine classes of `tests.test_answer_refs`, one command each (`ScopeTest`, `NeedsHumanTest`, `FieldsTest`, `MalformedTest`, `UnreachableTest`, `StandingPassTest`, `StandingFailTest`, `StandingPlacementTest`, `PreviousScaffoldTest`) | each exit 0, `OK` (2, 3, 4, 2, 4, 7, 16, 4, 1 tests) |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|@skip\|skipTest\|expectedFailure" tests/test_answer_refs.py tests/test_answer_refs_docs.py` | one match: `tests/test_answer_refs.py:539`, a `self.skipTest(...)` inside `PreviousScaffoldTest` that fires only when no `FEAT-LOOP-2026-0267-*` folder exists. That folder is in this checkout, the class ran `OK` with no `skipped=` in its output, and no `unittest.skip`, `skipIf`, `skipUnless` or `expectedFailure` survives in either module |
| `cmp docs/methodology.md specfuse/loop/data/docs/methodology.md` | exit 0, identical |
| `cmp plugins/specfuse/skills/unblock-wu/SKILL.md .specfuse/skills/unblock-wu/SKILL.md` | exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid"; two `WARN:` lines that T01 and T02 declare no `produces_driver_helper`, and one that the gate has 41 acceptance criteria (above 20) |
| `python3 -m specfuse.loop.changelog_fragments check` after the three entries below | exit 0 |
| count of `INIT-` features in this repo (`grep -l "^feature_id: INIT-" .specfuse/features/*/PLAN.md`) | 0, as `GATE-01.md` clause 1 says |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run (`GATE-01.md` `broad_run`, `events.jsonl` `broad_run_result`, 03:09
UTC) reports `ok: true` with no failing gate; it ran 1099.8 seconds.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, scope | `ScopeTest` (`test_standalone_feature_is_exempt`, `test_orchestrated_feature_checks_unresolved_ref`); `FieldsTest.test_standalone_feature_exempt`; `PreviousScaffoldTest` | yes. A `FEAT-…` feature whose reference does not resolve gives no error, and one with every human-only field and no reference gives no `WARN:`. The same entry under `INIT-2026-0001/F01` is an error naming the unit file, the field and the reference. `PreviousScaffoldTest` lints this repo's `FEAT-LOOP-2026-0267` folder with and without `lint_answer_refs` and gets the same list. Gap: that folder has none of the new keys, so the "exactly as before" half rests on one fixture. |
| 2, the four fields | `FieldsTest` (missing reference warns once per field; a matching reference passes every field; one changed character is an error in every field); `NeedsHumanTest`; `MalformedTest`; `UnreachableTest.test_unknown_reference_is_still_an_error` (exit 2 on all four fields); `ScopeTest` | yes. Each of `re_arm_history[0].reason`, `judge_edit_acknowledged.reason`, `evidence` and `judge_disabled_reason` gets one `WARN:` naming the file and the field, passes with byte-equal text, and is an error naming the field and the reference when one character changes, when the pattern fails, or when the command exits 2. Gaps (follow-up 1 to 3): the pattern's bounds, the exactness of "byte for byte", and which fields are selected are each pinned by one case. |
| 3, unreachable orchestrator | `UnreachableTest` (`test_state_unset`, `test_no_specfuse_on_path`, `test_command_fails_with_exit_one`); `MalformedTest.test_malformed_is_an_error_with_state_unset`; `StandingPlacementTest.test_placement_error_with_state_unset` | yes. Each cause gives exactly one `NOTE:` line naming it, and the lint returns no error. A malformed reference is still an error with the state unset. Exit codes other than 0, 2 and 1 are not each run (see "did NOT verify"). |
| 4, standing references | `StandingPassTest`; `StandingFailTest`; `StandingPlacementTest` | yes. All five conditions are broken one at a time (`test_scope_missing`, `test_scope_absent`, `test_at_after_entry`, `test_revoked_before_entry`, `test_revoked_without_a_date`, `test_prior_attempt_failed_tests`, `test_prior_attempt_null_class`, `test_no_prior_attempt`, `test_only_later_or_foreign_attempts`, `test_events_file_missing`, `test_command_empty`, `test_output_missing`, `test_no_failure_evidence`); each is one error naming the condition, and `test_failures_are_reported_together` reports four at once. A standing reference in `judge_edit_acknowledged`, a human unit and `judge_disabled_answer_ref` is an error each. The pass cases include `environment`, revoked after T, `at == T`, offsets compared as instants, and the last prior attempt winning. Gap (follow-up 4): three boundaries are not tested. |
| 5, re-arm evidence and docs | `AnswerRefsDocs` in `tests/test_answer_refs_docs.py` (`test_skill_copies_identical`, `test_skill_names_fields`, `test_docs_copies_identical`, `test_docs_name_contract`); `tests/test_judge_path_registry.py`; `tests.test_skills_vendored_in_sync`; `tests.test_scaffold_data_in_sync` | yes. Both skill copies are byte-identical and name `failure_evidence`, `answer_ref`, `gate`, `command`, `output`, `could_not_run` and the operator's-own-words rule; both docs copies are identical and name the eleven terms of the clause; the judge-path registry test passes with `answer_refs.py` classified (`arm_eval.py:117`). Gap (follow-up 5): the skill test pins words, not the instruction to copy from the last `could_not_run` event. |

No `unittest.skip`, `skipIf`, `skipUnless` or `expectedFailure` survives in `tests/test_answer_refs.py`
or `tests/test_answer_refs_docs.py`. The one conditional `skipTest` (line 539) did not fire.

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, the two test modules, the docs and
both skill copies), then both modules (`tests.test_answer_refs`, `tests.test_answer_refs_docs`,
47 tests). The unmodified copy was green first, and a no-op replacement ("control") survived, as it
must. A run that did not finish in 90 seconds would have been stopped and listed as "hung"; none was.
The doc and skill rows were first run replacing only the first occurrence of a term that appears
several times, which made five of them survive wrongly; they were re-run replacing every occurrence,
and that second run is the one reported.

| Substitution | Result |
|---|---|
| `INIT-` prefix check removed (scope) | caught |
| pattern without `standing` | caught |
| pattern slug length 64 raised to 200 | **survives (gap, follow-up 1)** |
| pattern year `\d{4}` widened to `\d{4,5}` | **survives (gap, follow-up 1)** |
| byte equality replaced by strip equality | **survives (gap, follow-up 2)** |
| the `WARN:` for a missing reference removed | caught |
| `WARN:` printed for empty text too | **survives (gap, follow-up 3)** |
| `judge_disabled` gate dropped (field read when the flag is false) | **survives (gap, follow-up 3)** |
| `evidence` read on any unit, not only `type: human` | **survives (gap, follow-up 3)** |
| exit 2 treated as "could not ask" | caught |
| exit 1 treated as "unknown reference" | caught |
| the `specfuse`-on-PATH check removed | survives; not a gap: `subprocess.run` then raises `FileNotFoundError`, which is skipped with a `NOTE:` that still names `specfuse`, so behaviour is the clause's |
| malformed reference skipped when the state is unset | caught |
| note printed once per field | caught |
| standing reference accepted outside `re_arm_history` | caught |
| standing scope check removed | caught |
| `at > T` changed to `at >= T` | caught |
| `revoked_at <= T` changed to `revoked_at < T` | **survives (gap, follow-up 4)** |
| revocation check removed | caught |
| class `environment` not accepted | caught |
| any `could_not_run` class accepted | caught |
| outcome check removed | survives; the `failed` / `tests` case still errors through the class check, and that message also contains "could_not_run", so no test sees a wrong wording. Part of follow-up 4 |
| prior attempt `ts >= T` changed to `ts > T` | **survives (gap, follow-up 4)** |
| another unit's attempt accepted | caught |
| first prior attempt used, not the last | caught |
| `failure_evidence.command` not required | caught |
| `failure_evidence.output` not required | caught |
| whitespace-only `command` / `output` accepted | **survives (gap, follow-up 4)** |
| standing reference's text compared with the field | caught |
| `lint_answer_refs` not called from `lint()` | caught |
| docs: `SPECFUSE_ORCH_STATE` removed (both copies) | caught |
| docs: `re-arm-non-code-failure` removed | caught |
| docs: "`INIT-` features only" removed | caught |
| docs: `judge_disabled_reason` removed | caught |
| docs: packaged copy made different | caught |
| skill: `could_not_run` removed (both copies) | caught |
| skill: `failure_evidence` removed | caught |
| skill: "The evidence text is the operator's, verbatim." removed | caught |
| skill: one copy made different | caught |
| skill: "is copied, not authored" removed | **survives (gap, follow-up 5)** |

Thirty-nine substitutions besides the control: twenty-seven caught, eleven survive as gaps, one survives
as not a gap. For every survivor the unmodified code is correct: each was read against
`answer_refs.py` and the clause wording.

## What the loop did NOT verify

- **Resolution against a real orchestrator** (`PLAN.md`'s post-merge checklist): in an orchestrated
  feature whose PM recorded a `needs_human` answer with the orchestrator release carrying
  specfuse/orchestrator#222, `specfuse lint` with `SPECFUSE_ORCH_STATE` set should resolve a re-arm's
  `answer_ref` against the real `specfuse pm answer show` and pass, and editing one character of the
  reason should then fail it. Every test resolves through a fake `specfuse` written for the tests,
  which exits 2 for an unknown reference and 64 for a wrong argument shape. The real command's
  argument names, its JSON (`answer.text`, `scope`, `at`, `revoked`, `revoked_at`) and its exit codes
  were taken from the plan's decisions, not observed. It cannot be observed before merge.
- That an unreachable orchestrator is skipped for every exit other than 0 and 2. Only exit 1 is run;
  the code treats any other non-zero exit the same, which was read, not run. An exit 0 whose
  standard output is not JSON raises inside `resolve_answer` and is skipped with a note; no test
  runs it, and the clause does not say.
- A resolved payload with an unexpected shape: no `answer` key, or `answer.text` that is not a
  string, gives a "not byte-equal" error with a `None` text. Not run.
- That the file name appears in the changed-character error for every field. `ScopeTest` asserts the
  unit file for a re-arm entry; the other fields' tests assert the field and the reference only. The
  message is built from the file name in the code (read).
- That the real `unblock-wu` session follows the new skill text. The tests pin the skill's words;
  nobody ran a re-arm and checked that `failure_evidence` was copied from a real `could_not_run`
  event, or that `answer_ref` was written.
- That the real driver writes `attempt_outcome` events in the shape `_last_attempt_before` reads. The
  fixtures write `correlation_id` (the unit id), `outcome` and `failure_class` by hand; one
  `attempt_outcome` line in this feature's `events.jsonl` (T01, `outcome: passed`,
  `failure_class: null`) has that shape, but no real `could_not_run` event was read, and none exists
  in this repo's features.
- A multi-gate or multi-unit orchestrated feature with several re-arm entries on one unit. The
  fixtures hold one entry each (the multi-attempt case is in `test_last_outcome_before_entry_is_the_one_that_counts`
  only for events, not for entries).
- That the missing-reference `WARN:` is read by anyone. It is printed to standard output by
  `lint_answer_refs`, not returned, so `lint()` itself returns no error for it, and a caller that
  reads only the returned list never sees it. This is the plan's decision 4 (a warning), but whether
  the driver's own lint call shows the line was not observed.
- The red half of each "red first" criterion (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All added or changed; one changelog entry each in `changelog.d/`, tracing to
`FEAT-LOOP-2026-0268` and citing #3869.

1. The optional `answer_ref` next to each human-only field: `re_arm_history[].answer_ref`,
   `judge_edit_acknowledged.answer_ref`, and `answer_ref` on a `type: human` unit; PLAN.md's new
   `judge_disabled_reason` and `judge_disabled_answer_ref`. The reference pattern is
   `INIT-YYYY-NNNN#(needs_human|standing)/<slug>`, and a `standing` reference is accepted only in
   `re_arm_history[].answer_ref` (added). Written in `docs/methodology.md`.
2. `re_arm_history[].failure_evidence` with `gate`, `command` and `output`, copied by `unblock-wu`
   from the unit's last `could_not_run` event (added). Written in the `unblock-wu` skill and
   `docs/methodology.md`.
3. `specfuse lint` checks answer references, for `INIT-` features only, using
   `SPECFUSE_ORCH_STATE` and `specfuse pm answer show` (changed): a missing reference is a `WARN:`;
   a malformed, unresolved, non-byte-equal or condition-failing reference is an error; an
   unreachable orchestrator is one `NOTE:` line.

**Upgrade effect to read before release.** Nothing changes for a feature whose `feature_id` does not
start with `INIT-` or for one with none of the new keys. This repo has no `INIT-` feature. In an
`INIT-` feature, a field that already holds text now prints a `WARN:` until it names a reference, and
a reference that is wrong is a lint error, so a consumer who adds `answer_ref` values can fail the
lint on a typo. The driver's `judge_disabled` behaviour is unchanged; `judge_disabled_reason` is read
by the lint only.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The four producing units cost $1.3780 against $23.00 planned for them; the feature's plan total is
$28.00 (`planned_cost_usd` in `PLAN.md`: the four units' $23.00 plus this close's $5.00), and the
gate's `cost_budget_usd` is $34.00. All four units passed on attempt 1, so no re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $7.00 | $0.3914 | 1 |
| T02 | $6.00 | $0.3915 | 1 |
| T03 | $6.00 | $0.4007 | 1 |
| T04 | $4.00 | $0.1944 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the four units | $23.00 | $1.3780 | |

- Spend is 6.0% of the four units' plan, 4.9% of the feature's plan, and 4.1% of the gate budget.
  The plan over-allocated. `task_completed` carries the same figure per unit as `attempt_outcome`
  (each unit's `cumulative_cost_usd` equals its `cost_usd`), so the two sums agree.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work this session did (reading the rules, the two test
  modules and the implementation, about forty probe runs of two modules, the changelog entries) is
  small; the figure is not measured.
- What `events.jsonl` does not price: the broad run (03:09 UTC, 1099.8 seconds, `ok: true`) and the
  judge session, which has not run. `events.jsonl` has 54 `gate_result` events across the four units;
  none is priced either.
- Off-plan signal: one `judge_editing_terminal` escalation (03:09 UTC), predicted in `PLAN.md`
  decision 8 and acknowledged by the operator before this close dispatched (12:27 UTC, a nine-hour
  wait with no spend). Three `driver_staleness_detected` events (reason `driver_restart_required`,
  after T01, T02 and T03) record that the units edited driver modules; no unit failed because of
  them.

### Failure-class breakdown

No attempt failed: `events.jsonl` has four `attempt_outcome` events, all `passed` on attempt 1 with
`failure_class: null`. The one broad run was clean.

## Reflection for the next feature

The close found the clauses covered and five places where a test pins a word or one case instead of
the clause. Each is small and listed in `FOLLOW-UPS.md`; none needs a production change.
