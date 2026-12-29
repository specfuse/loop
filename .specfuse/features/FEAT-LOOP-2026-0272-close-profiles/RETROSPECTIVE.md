<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0272, a feature chooses a `light` or `full` close, and a gate that went off plan is closed under `full`

## Gate 1

## Verdict

`met` (advisory; the judge settles it). Every clause has a test class that asserts it, no
`unittest.skip` survives in `tests/test_close_profile_*.py`, and no probe or reading showed the
unmodified code contradicting a clause. The mutation probes found 25 substitutions that no test in
the six gate modules or in the neighbour modules the units name catches; one of them (5j) is likely an
equivalent mutant and the other 24 are gaps. For each of the 24, the unmodified code was read (and, for
clause 3, run) against the clause wording and does what the clause says, so under `GATE-01.md` ("How a mutation probe counts") they are proof gaps, recorded in
`FOLLOW-UPS.md`, and do not make the verdict `not_met`. Clause 2 is the thinnest: its "same ids in
the same order as HEAD" half is asserted only indirectly (see its row below). A reader who rules that
half "no test class asserts it" would move the verdict; the evidence for either reading is below.

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
script lived under `$TMPDIR`; no source or test file in the checkout was edited. This session ran no
git command that writes; it ran two read-only ones (`git log -1` in the main checkout and `git status
--short` here) that the close contract forbids, and says so rather than hide it. The working tree
differs from the last commit only by this close's own files (this folder's bookkeeping,
`changelog.d/FEAT-LOOP-2026-0272-…md`).

carried forward: 0 criteria, re-measured: 20

`GATE-01-CRITERIA.md` carries twenty criteria (T01#1 to T06#3), all `unverified` when the close began
and none carried from an earlier attempt (the worklist in the unit prompt says the same). The "red
first" criteria ask that a test fail on the old tree; this session did not run the old tree, so those
stay `unverified`. The rest are covered by the runs below.

### feature_oracle: PASS

`python3 -m unittest tests.test_close_profile_oracle -v -b`: exit 0, `Ran 3 tests`, `OK`, no skips
(`test_adopted_close_without_lesson_passes`, `test_standalone_close_without_lesson_fails_naming_close_b`,
`test_adopted_off_plan_close_is_held_to_full`).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_close_profile_oracle tests.test_close_profile_resolution tests.test_close_profile_readers tests.test_close_profile_contract_check tests.test_close_profile_plan_next tests.test_close_profile_docs -b` | exit 0, `Ran 64 tests`, `OK` (outside the sandbox: inside it, three `UnplannedHaltTest` tests error on a write under `~/.claude/session-env`, the driver's `require_session_env_writable`; that is the sandbox, not the code) |
| `python3 -m unittest tests.test_closing_requirements tests.test_lint_closing tests.test_closing_deliverable_guard tests.test_conditional_reflection tests.test_closing_guard_contracts tests.test_judge_path_registry tests.test_dispatch_skeleton tests.test_loop_criteria_skeleton tests.test_lint_plan_errors tests.test_lint_plan_contract_fields tests.test_lint_planning_sections tests.test_gate_eval_intermediate_wiring tests.test_gate_eval_terminal_wiring tests.test_gate_eval tests.test_autoclose_gate_note tests.test_scaffold_data_in_sync tests.test_skills_vendored_in_sync tests.test_draft_feature_answers_mode tests.test_adopt_feature tests.test_adopt_scaffold_contract tests.test_load_bearing_close_lint -b` (every neighbour the units T01 to T06 name) | exit 0, `Ran 274 tests`, `OK` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|self.skipTest\|@skip\|expectedFailure"` over `tests/test_close_profile_*.py` | no match (exit 1). A looser `grep skip` matches only the test name `test_light_skeleton_skips_failure_class_summary` |
| `python3 -m specfuse.loop.close_profile <this feature dir> --gate 1` | exit 0, `close profile: full (default; gate 1)` (this feature has no `initiative:` and no key) |
| `grep -l "^initiative:" .specfuse/features/*/PLAN.md` (the arming probe in `GATE-01.md`) | no file; no adopted feature is in flight in this repository |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid" |
| `python3 -m specfuse.loop.changelog_fragments check` after the entry below | exit 0 |

Not run by this session: the full suite, coverage, the bats suites and the other `tier: broad` gates.
The driver's broad run (`GATE-01.md` `broad_run`, `events.jsonl` `broad_run_result`, 04:14 UTC)
reports `ok: true` with no failing gate and ran 1828.9 seconds. Its tree pin predates this close's
files, which are bookkeeping only.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, key and resolution | `DeclaredProfileTest` (`test_initiative_defaults_to_light`, `test_no_key_defaults_to_full`, `test_empty_initiative_defaults_to_full`, `test_explicit_full_overrides_initiative`, `test_explicit_light_without_initiative`, `test_unknown_explicit_value_resolves_to_full`, `test_constants`); `LintKeyTest` (`test_valid_values_lint_clean`, `test_unknown_values_are_one_error_naming_the_set`, `test_own_feature_folder_lints_clean`); off-plan: `LightCloseEndToEndTest.test_adopted_off_plan_close_is_held_to_full`, `CliTest.test_off_plan_reason_is_named` | yes. `full` and `light` lint clean; `medium` and the integer `1` are one `lint_plan` error each naming `['full', 'light']`; no key resolves by `initiative:` (empty or blank counts as none) and an explicit key wins both ways; a declared `light` becomes `full` on a `replan` and the reason names `loop.reflection_required`. Gap: the fail-closed paths for an unreadable PLAN and an unidentified gate are only partly tested (follow-up 7). |
| 2, `full` unchanged | `LightCloseEndToEndTest.test_standalone_close_without_lesson_fails_naming_close_b` (a no-key close fails on `close-b` in `lint --closing` and in `assert_closing_deliverables`); `LightSkeletonTest.test_standalone_close_skeleton_is_the_full_skeleton`; `PromptSectionTest.test_full_close_body_names_full_in_one_line`; `ContractTaggingTest.test_full_profile_runs_no_close_p`, `test_registry_lists_close_p_for_light_only`; `IntermediateLightTest.test_standalone_intermediate_without_lesson_fails_naming_b`; the 274 existing neighbour tests | yes, with a gap. I compared the registry against an unmodified checkout of the main branch (a script loading both `closing_requirements.py` files): for `close`, `close-intermediate` and `plan-next`, `requirements_for(t)` and `requirements_for(t, "full")` return the same ids in the same order as the main checkout, and every field but `profiles` is equal; no registry key was added or removed. No test pins that list, or the default argument of `requirements_for`: probes 2a and 2c survive (follow-up 1). |
| 3, `light` requirements | `LightCloseEndToEndTest.test_adopted_close_without_lesson_passes` (no lesson, no `LEARNINGS-pending.md`, `## Measurements` and the contract section only: lint exit 0, guard `(True, "")`); `IntermediateLightTest.test_adopted_on_plan_intermediate_without_lesson_passes`; `ContractTaggingTest.test_registry_lists_close_p_for_light_only` | yes, with gaps. close-b and close-intermediate-b are not required under `light` (probes 3a, 3b caught). That close-a, close-c, close-d, close-k, close-m, close-n, close-o and close-i still are is asserted by no test: dropping any of the eight under `light` survives (probes `3-close-*`; follow-up 2). I ran the code on an adopted fixture to check the clause: with no `RETROSPECTIVE.md`, close-a and close-c fail; with no `verdict:`, close-d; a `not_met` without `FOLLOW-UPS.md`, close-m; no `### feature_oracle:` line, close-n; a real change with no changelog entry, close-k; close-h and close-i print as post-pass NOTEs. close-o is read from the registry (no `profiles` field). No new section beyond `## Measurements` and the contract section is required: the oracle passes with exactly those two. |
| 4, one resolver for every reader | `LightCloseEndToEndTest` (lint and guard); `LightSkeletonTest` (five tests); `PromptSectionTest` (four tests) | yes, with a gap. `lint_closing`, `assert_closing_deliverables`, `_precreate_retrospective_stub` and `format_close_profile_section` each call `effective_close_profile`; forcing any one to `full` fails a test (probes 4a to 4g, 4j, 4k, 4m caught). Under `light` the skeleton holds both headings once across two calls, no failure-class breakdown, and keeps an existing heading; under `full` it is the HEAD skeleton. Gap: the prompt's reason is asserted by no test (probes 4h, 4i; follow-up 3). |
| 5, planned versus shipped | `ContractTaggingTest` (11 tests), `ParseContractChangesTest` (3), `UnplannedHaltTest` (4) | yes, with a gap. Under `light` close-p fails an absent section, an untagged bullet and a `planned:` quote none of `PLAN.md`, `GATE-NN.md` or a non-closing unit file contains (a quote only in the close unit's own file fails); matching collapses whitespace and ignores case; the `n/a` line passes. An `unplanned` bullet halts the terminal close `blocked_human` before the judge without charging an attempt, unless `contract_changes_acknowledged` names it, and `lint --closing` prints a NOTE; under `full` close-p does not run (probe 2d caught). Gap: the halt's own `full` guard is asserted by no test (probe 5k; follow-up 4). |
| 6, adopted `plan-next` auto-closes on plan | `AdoptedPlanNextTest` (11 tests) | yes, with gaps. An on-plan adopted `light` feature whose next gate lists a drafted unit writes the review stub, marks the unit `done` with `auto_close: true` and emits one `auto_close_decision` with `gate_type: plan-next`; it dispatches on a `replan`, when the next gate lists only its close, with no `initiative:`, under `close_profile: full`, with the unit's `auto_close_disabled`, and with `--force-full-close`; the run loop calls it and passes the override (probes 6b, 6c, 6e to 6k caught). Gaps: a standalone feature with an explicit `close_profile: light` (probe 6a) and the auto-close predicate itself (probe 6d) are never reached by a test (follow-up 5). |
| 7, authoring, arming and the rule | `CloseProfileDocsTest` (4 tests), `AdoptedCloseScaffoldTest` (3), `CliTest` (4) | yes, with gaps. The CLI prints the profile and why and exits 2 on a missing PLAN; both copies of the rule and the vendored skills are byte-identical (they were here too: `diff` of each pair is empty); the rule names `close_profile`, both profiles, `initiative:`, `loop.reflection_required`, `contract_changes_acknowledged` and close-p; `/draft-feature` states "at most 5 substantive" and `close_profile: light`; `/arm-gate` names the CLI; `adopt_feature._close_wu` scaffolds the light body for a candidate with an initiative and the standalone body without. The docs are pinned by needles, not by what they say: eight wording substitutions survive (probes 7a, 7c to 7h; follow-up 6). |

No `unittest.skip`, `skipIf`, `skipUnless`, `skipTest` or `expectedFailure` survives in
`tests/test_close_profile_*.py` (six modules, 64 tests).

### Flag-scope table: the test that asserts each "yes" row

| Code path | Test that asserts it |
|---|---|
| `closing_requirements.requirements_for` | `ContractTaggingTest.test_registry_lists_close_p_for_light_only` (the `light` and `full` lists differ by close-p), and the close-b and close-intermediate-b filter by `LightCloseEndToEndTest` and `IntermediateLightTest`. The default argument is asserted by no test (follow-up 1) |
| `lint_closing.lint_closing` | `LightCloseEndToEndTest` (three tests), `IntermediateLightTest` (two), `ContractTaggingTest` (the lint half of `_check`), `UnplannedHaltTest.test_lint_exits_zero_with_a_note_naming_the_change` |
| `loop.assert_closing_deliverables` | the same classes' guard half (`fx.guard()`, `_guard`): `LightCloseEndToEndTest`, `IntermediateLightTest`, `ContractTaggingTest` |
| `loop.precreate_dispatch_skeleton` | `LightSkeletonTest` (five tests, through `_precreate_retrospective_stub`, which `precreate_dispatch_skeleton` calls); the call itself by the existing `tests.test_dispatch_skeleton` (probe 4l: caught there, not in the six modules) |
| `loop.prepare_unit_dispatch` prompt section | `PromptSectionTest` (four tests, through `prepare_unit_dispatch`) |
| close-p halt before the judge | `UnplannedHaltTest.test_unplanned_change_halts_before_the_judge`, `test_acknowledged_change_proceeds_to_the_judge`, `test_planned_change_does_not_halt` |
| `plan-next` dispatch branch in `loop.run` | `AdoptedPlanNextTest.test_run_wires_plan_next_branch_with_override` and the auto-close tests above |
| `adopt_feature._close_wu` (initiative only) | `AdoptedCloseScaffoldTest` (three tests) |

The "no" rows, read rather than tested: `verify_post_pass_invariants` (close-h, close-i),
`maybe_auto_close_intermediate`, `maybe_auto_close_terminal`, `judge.build_judge_bundle` and the judge
session contain no reference to `close_profile` or `effective_close_profile` (`grep` over
`specfuse/loop/*.py`: the references are in `lint_closing.py`, `lint_plan.py`, `loop.py` at the five
sites above and `maybe_auto_close_plan_next`, and `arm_eval.py`'s module list). No test asserts any of
the four "no" rows: a `light` close still gets close-h and close-i as post-pass NOTEs from lint.

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, `tests/`, `plugins/`, `docs/`,
`.specfuse/`), then the six modules (64 tests); a probe that left them green was then run against the
20 neighbour modules (the 21 above less `tests.test_draft_feature_answers_mode`, whose tests read the
repository's git history, which the copy does not have). The unmodified copy was green on both first. Each run was capped at 120 seconds;
none hung. One substitution that did not match the source text was fixed and re-run.

77 probes: 49 caught by the six modules, 3 caught only by a neighbour module, 25 survive.

| Clause | Substitution | Result |
|---|---|---|
| 1 | lint error drops the allowed set; lint accepts any string; initiative no longer defaults to `light`; explicit key ignored when `initiative:` is set; explicit `light` not honoured; off-plan fallback disabled; off-plan reason omits the signal; unknown value resolves to `light`; blank initiative counts as adopted (1a to 1i) | caught, all nine |
| 1 | unreadable PLAN resolves to `light` (1j) | caught by `tests.test_closing_deliverable_guard` only |
| 1 | gate not identified keeps the declared `light` (1k) | **survives (gap, follow-up 7)** |
| 2 | `requirements_for` default profile is `light` (2a) | **survives (gap, follow-up 1)** |
| 2 | close-e owed under `light` only (2b) | caught by `tests.test_lint_closing` only |
| 2 | close-m owed under `light` only (2c) | **survives (gap, follow-up 1)** |
| 2 | close-p owed under every profile (2d); close-a and close-b swapped in the list (2e) | caught, caught |
| 3 | close-b owed under `light` (3a); close-intermediate-b owed under `light` (3b) | caught, caught |
| 3 | close-a, close-c, close-d, close-k, close-m, close-n, close-o, close-i dropped under `light` | **survive, all eight (gap, follow-up 2)** |
| 4 | lint always reads `full` (4a); guards always read `full` (4b); guard filter ignores the registry (4c); skeleton always `full` (4d); light skeleton omits Measurements (4e) or the contract heading (4f); prompt always `full` wording (4g); prompt skipped for close-intermediate (4j); prompt not appended (4k); skeleton reads PLAN without the gate (4m) | caught, all nine |
| 4 | skeleton not pre-created at dispatch (4l) | caught by `tests.test_dispatch_skeleton` only |
| 4 | light prompt omits the reason (4h); full prompt omits the reason (4i) | **survive (gap, follow-up 3)** |
| 5 | planned quote not checked (5a); untagged bullet accepted (5b); absent section accepted (5c); `n/a` line fails (5d); case-sensitive match (5e); no whitespace collapse (5f); acknowledgement ignored (5g); unplanned never halts (5h); halt charges an attempt (5i); corpus without `GATE` files (5l), with closing unit files (5m), without `PLAN.md` (5n); halt with no reset of the squash (5o) | caught, all thirteen |
| 5 | halt runs under `full` (5k) | **survives (gap, follow-up 4)** |
| 5 | halt also on a non-terminal `close` (5j) | survives; likely equivalent: `close` units sit in the terminal gate and earlier gates use `close-intermediate`, so no PLAN reaches the branch. Not pursued |
| 6 | `plan-next` auto-closes under declared `full` (6b), with nothing drafted (6c), overwrites a drafted review (6e), wrong `gate_type` (6f), unit not marked `auto_close` (6g), ignores the override (6h), ignores the unit's `auto_close_disabled` (6i), not called by the run loop (6j), override argument dropped (6k) | caught, all nine |
| 6 | `plan-next` auto-closes for a standalone feature (6a); ignores the auto-close predicate and the deliverable check (6d) | **survive (gap, follow-up 5)** |
| 7 | draft-feature threshold says 12 units (7b); adopt scaffold ignores the initiative (7i); CLI prints no source (7j); CLI missing PLAN exits 0 (7l) | caught, all four |
| 7 | threshold drops "one gate" (7a); "Larger features write no key" removed (7c); "Never write `close_profile:` for an adopted feature" removed (7d); `/arm-gate` names the CLI without `--gate` (7e); rule's "Why" paragraph (7f), "Minimum `RETROSPECTIVE.md`" lead (7g) and "drops one requirement" wording (7h) changed; CLI default gate fixed to 1 (7k) | **survive, all eight (gap, follow-up 6)** |

For every survivor but 5j the unmodified code or text was read against the clause and does what the
clause says. 5j is not claimed as a gap.

## What the loop did NOT verify

- **A real adopted close on a consumer repository** (`PLAN.md` post-merge checklist). Every fixture is
  a feature folder in a temporary git repository. No orchestrator-adopted feature, with a real
  `initiative:` and an orchestrator-written brief, has closed under `light`; that its close ends with
  only `## Measurements` and `## Consumer-visible contract changes`, no `LEARNINGS-pending.md`, and
  passes the real guards was not observed.
- **The orchestrator's merge watcher reading that close.** `GATE-01.md` asks that the verdict's
  location (decision 12: the close unit's frontmatter, not `RETROSPECTIVE.md`'s) be checked against
  specfuse/orchestrator#229 before arming. This session had no access to that repository or issue and
  did not check it. Whether the watcher still records a `light` close done is unknown.
- **A real halt and resume on an unplanned change** (the second post-merge checklist line). The
  `UnplannedHaltTest` cases drive `loop.run` twice in a temporary repository with `dispatch`, `verify`
  and the judge session stubbed; the test, not an operator, writes `contract_changes_acknowledged` and
  flips the unit to `pending`. No real agent session, `/unblock-wu` or judge ran, so a real halt and
  resume on an unplanned change was not observed.
- **A real `plan-next` auto-close in a running driver.** `AdoptedPlanNextTest` calls
  `maybe_auto_close_plan_next` and a patched `run`. The unit's own result note says the auto-written
  `GATE-(N+1)-REVIEW.md` stub carries no `open_questions` frontmatter, so arm predicate class 7 vetoes
  auto-arm on it (a human `/arm-gate` still works). No test covers that interaction, and no arm run
  saw it.
- **The `/draft-feature` and `/arm-gate` skills in a live session.** Their text is pinned (needles);
  no session drafted a small standalone feature and wrote `close_profile: light`, or armed a gate and
  showed the CLI line.
- **A light-shaped `adopt_feature` close body in a real adoption.** `AdoptedCloseScaffoldTest` builds
  the folder in a temporary directory; no real candidate was adopted, and no close ran from that body.
- **The judge on a `light` close.** Decision 8 leaves the judge unchanged and the flag-scope table
  says it does not read the profile; no `light` close has reached it, so how it reads a retrospective
  with no `## Verdict` narrative is untested here.
- **The close-p halt's `blocked_human` brief to an operator.** The six-part text was asserted for the
  change names and the key to write; its readability was not judged.
- The red half of each "red first" criterion (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

Added and changed; one changelog entry,
`changelog.d/FEAT-LOOP-2026-0272-a-feature-can-choose-how-heavy-its-close.md`, written with
`python3 -m specfuse.loop.changelog_fragments add`, tracing to `FEAT-LOOP-2026-0272` and citing #3936.

1. `close_profile: full | light` in PLAN.md frontmatter (added). Any other value is a `lint_plan`
   ERROR and is read as `full`. A PLAN with a non-empty `initiative:` and no key now defaults to
   `light` (changed for adopted features; a PLAN with neither behaves as before). Written in
   `close-discipline.md` §1b.
2. The `light` profile (added): close-b and close-intermediate-b, the lesson, are `full` only, so a
   `light` close may leave `LEARNINGS-pending.md` and the narrative retrospective empty. Every other
   closing requirement still binds. A gate that went off plan (`loop.reflection_required`) is held to
   `full` whatever the PLAN says.
3. `python3 -m specfuse.loop.close_profile <feature-dir> [--gate N]` (added): prints one line naming the
   effective profile and why; exit 2 when there is no `PLAN.md`.
4. close-p and its halt (added, `light` only): every bullet of `## Consumer-visible contract changes`
   ends `— planned: "<quote>"` or `— unplanned`; an absent section, untagged bullet or a quote the plan
   does not contain fails the close. An `unplanned` bullet halts the terminal close `blocked_human`
   before the judge until the close unit's `contract_changes_acknowledged` names it. A new
   `unplanned_contract_change` halt reason and a new unit frontmatter key.
5. The adopted `plan-next` auto-close (changed): for an adopted feature under `light`, a `plan-next`
   whose next gate already lists a non-close unit auto-closes when the gate stayed on plan, writing a
   `GATE-(N+1)-REVIEW.md` stub and one `auto_close_decision` with `gate_type: plan-next`.
6. A `## Close profile` section in the prompt of a `close` or `close-intermediate` session, a changed
   dispatch skeleton under `light`, and a light-shaped close body from `adopt_feature` for a candidate
   with an initiative (changed).
7. `close-discipline.md` (both copies), `/draft-feature` and `/arm-gate` (canonical and vendored) say
   all of the above (changed).

**Upgrade effect to read before release.** A PLAN without the key and without `initiative:` behaves as
before, byte for byte in the requirement list. An adopted feature in flight changes default to
`light`: its next close needs no lesson, and its `## Consumer-visible contract changes` bullets need a
tag or close-p fails the close. No adopted feature is in flight in this repository (the `initiative:`
grep above); a consumer's are not known.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The six producing units cost $4.2798 against $26.00 planned for them; the feature's plan total is
$31.00 (`planned_cost_usd` in `PLAN.md`: the six units' $26.00 plus this close's $5.00), and the gate's
`cost_budget_usd` is $38.00.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $5.50 | $0.7089 | 1 |
| T02 | $5.00 | $0.3291 | 1 |
| T03 | $3.00 | $0.6678 ($0.5090 + $0.1587) | 2 |
| T04 | $4.50 | $1.5223 | 1 |
| T05 | $4.50 | $0.6361 | 1 |
| T06 | $3.50 | $0.4157 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the six units | $26.00 | $4.2798 | |

- Spend is 16.5% of the six units' plan, 13.8% of the feature's plan and 11.3% of the gate budget.
  The plan over-allocated; the largest single unit, T04 (the planned-versus-shipped check and its
  halt), used 33.8% of its $4.50. `task_completed` carries the same per-unit figures as
  `attempt_outcome`; the two sums agree to the cent ($4.27981).
- Re-dispatch spend: $0.5090 (11.9% of the producing spend), all of it T03's first attempt, refused
  `produces_not_in_diff`. T03 listed `specfuse/loop/closing_requirements.py` in `produces:`; T01 had
  already added the one `profiles=FULL_ONLY` entry T03 needed, so the file was unchanged and the
  second attempt declared `produces_unchanged:` with the evidence. This is the pattern
  `.specfuse/LEARNINGS.md` already records for `produces:` over a path the unit may not edit; it
  cost 112 seconds and $0.51.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. The work this session did (reading the rule, six test modules and the source, 77
  probe runs of six modules plus 28 runs of 20 neighbour modules, the changelog entry) is larger than the 0269 close's;
  the figure is not measured. `events.jsonl` has 263 events before this close.
- What `events.jsonl` does not price: the broad run (04:14 UTC, 1828.9 seconds, `ok: true`) and the
  judge session, which has not run. It has 72 `gate_result` events; none is priced.
- Off-plan signal: `loop.reflection_required` returns true for this gate, which is why this section
  and the failure-class breakdown below are owed. The two events behind it are T03's refused attempt
  and the `human_escalation` (`judge_editing_terminal`, 04:14 UTC) that stopped the terminal close
  until the operator acknowledged the judge-surface edits (`terminal_judge_editing_acknowledged`,
  12:15 UTC). Six `driver_staleness_detected` events (reason `driver_restart_required`, one after each
  unit) record that the units edited driver modules; none halted and no unit failed because of one.
  There is no `replan` event.

### Failure-class breakdown

One non-passing attempt: T03 attempt 1, `produces_not_in_diff` (signature `closing_requirements.py`),
$0.5090, 112.5 agent seconds, fixed by attempt 2. `summarize_attempt_failure_classes` reports "no
non-passing attempts in scope" for the gate; the `attempt_outcome` event is the source here. The other
six attempts passed on attempt 1. The one broad run was clean.

## Reflection for the next feature

The gate's clauses are covered where the walking skeleton and the per-unit tests aimed, and thin where
a new field's default is the claim. The `profiles` field defaults to both profiles, so "every
requirement except the two lesson ones is unchanged" is the whole backward-compatibility argument,
and no test states it: the default argument of `requirements_for`, the full list per type, and the
eight requirements `light` keeps all survive a substitution. The `plan-next` auto-close has the same
shape: two refusals (`not_adopted`, `close_profile_not_light`) overlap on every fixture, so each hides
the other. None of the 24 gaps needs a production change; `FOLLOW-UPS.md` lists seven, and the first two
are one table-driven test over `CLOSING_REQUIREMENTS`. The lessons are staged in
`LEARNINGS-pending.md`.
