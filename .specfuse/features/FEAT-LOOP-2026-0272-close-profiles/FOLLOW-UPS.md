<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0272

Seven proof gaps. The unmodified code behaves as each clause says, so under `GATE-01.md` ("How a
mutation probe counts") none makes the verdict `not_met`; each is recorded so a test can close it.
Every probe id below is a row of `RETROSPECTIVE.md` "Mutation probe": a substitution in a copy of the
tree under which the six gate-1 test modules (64 tests) and the 20 neighbour modules the units name
stayed green.

### `full` is not pinned to the registry it had before (clause 2)

**Tracked as #3947.**

**Criterion (verbatim).** "For every closing type, `requirements_for(t)` and `requirements_for(t,
"full")` return the requirement ids `requirements_for(t)` returns on HEAD, in the same order"

**Evidence.** Probe 2a changes the default argument of `requirements_for` to `"light"` and probe 2c
makes close-m `light` only; neither fails a test. A script loading `closing_requirements.py` from an
unmodified main checkout and from this tree prints equal id lists and equal fields (but `profiles`)
for `close`, `close-intermediate` and `plan-next`, so the code is right today.

**Re-run condition.** A test pins the id list of each closing type under `requirements_for(t)` and
`requirements_for(t, "full")`, and the `light` list as the `full` list less close-b and
close-intermediate-b plus close-p; probes 2a and 2c then fail.

### The requirements `light` keeps are not asserted (clause 3)

**Tracked as #3948.**

**Criterion (verbatim).** "close-a, close-c, close-d, close-k, close-m, close-n, close-o and close-i
still are [required]."

**Evidence.** Probes `3-close-a`, `3-close-c`, `3-close-d`, `3-close-k`, `3-close-m`, `3-close-n`,
`3-close-o` and `3-close-i` each drop one requirement under `light`; all eight survive. On an adopted
fixture the code fails close-a and close-c with no `RETROSPECTIVE.md`, close-d with no `verdict:`,
close-m on a `not_met` with no `FOLLOW-UPS.md`, close-n with no `### feature_oracle:` line and close-k
on a real change with no changelog entry; close-h and close-i print as post-pass NOTEs.

**Re-run condition.** One test per kept requirement builds the `LightCloseEndToEndTest` fixture, omits
that requirement's artifact and asserts `lint --closing` and `assert_closing_deliverables` fail naming
it (close-i and close-h: the NOTE; close-o: a fixture with a `GATE-NN-CRITERIA.md` carrying a carried
entry).

### The close's prompt names the profile but not its reason in any test (clause 4)

**Tracked as #3949.**

**Criterion (verbatim).** "the prompt section names the profile, its reason and the optional
sections"

**Evidence.** Probe 4h removes the reason from the `light` prompt section and probe 4i from the `full`
one; both survive. `PromptSectionTest` asserts `light`, `LEARNINGS-pending.md`, `optional` and, for
`full`, one line.

**Re-run condition.** `PromptSectionTest` asserts the reason `effective_close_profile` returns (the
initiative sentence under `light`, the default sentence under `full`) occurs in the section.

### The halt's `full` guard is untested (clause 5)

**Tracked as #3950.**

**Criterion (verbatim).** "under `full`, close-p does not run"

**Evidence.** Probe 5k makes `unplanned_contract_changes` read the section under every profile; it
survives. `test_full_profile_runs_no_close_p` covers lint and the guard, not the halt. The code returns
`[]` when the effective profile is not `light`.

**Re-run condition.** A `UnplannedHaltTest` case runs a standalone close whose section has an
`— unplanned` bullet to the judge without a halt. (Probe 5j, a halt on a non-terminal `close`, is likely
an equivalent mutant and is not asked for.)

### Two `plan-next` refusals hide each other (clause 6)

**Tracked as #3951.**

**Criterion (verbatim).** "It is dispatched when the gate is off plan, when the next gate has nothing
drafted, for a standalone feature, and for an adopted feature with `close_profile: full`"

**Evidence.** Probe 6a removes the `not_adopted` refusal and probe 6d removes the auto-close predicate
and the deliverable check; both survive. Every standalone fixture also resolves to `full`, so the
profile refusal fires first; every off-plan fixture is refused by the profile before the predicate runs.

**Re-run condition.** A standalone fixture with an explicit `close_profile: light` dispatches
`plan-next`, and a fixture on plan by `reflection_required` that the predicate still refuses (for
example a missing declared deliverable) dispatches.

### The docs and skills are pinned by needles (clause 7)

**Tracked as #3952.**

**Criterion (verbatim).** "`/draft-feature` (canonical and vendored copies) states the decision-21
threshold and writes the key; `/arm-gate` runs that CLI. `close-discipline.md` and its packaged copy
name both profiles, what each requires, the off-plan fallback and why."

**Evidence.** Probes 7a (threshold loses "one gate"), 7c ("Larger features write no key"), 7d ("Never
write `close_profile:` for an adopted feature"), 7e (`/arm-gate` loses `--gate <N>`), 7f (the rule's
"Why" paragraph), 7g (the "Minimum `RETROSPECTIVE.md`" lead), 7h ("drops one requirement") and 7k (the
CLI's default gate fixed to 1) all survive. `CloseProfileDocsTest` asserts the rule's needles, one
threshold phrase and the CLI string.

**Re-run condition.** `CloseProfileDocsTest` asserts the threshold sentence whole, the adopted-feature
sentence, `--gate`, and one phrase of each rule paragraph (what `light` drops, the minimum, the
off-plan fallback, why); a multi-gate `CliTest` fixture makes probe 7k fail.

### The fail-closed paths of the resolver are barely tested (clause 1, rule §1b)

**Tracked as #3953.**

**Criterion (verbatim).** "A declared `light` resolves to `full` when `loop.reflection_required` is
true for the gate"; the rule adds "when PLAN.md is unreadable, or when the gate cannot be identified".

**Evidence.** Probe 1k keeps the declared `light` when no gate is identified; it survives. Probe 1j
(an unreadable PLAN resolves to `light`) is caught only by `tests.test_closing_deliverable_guard`.

**Re-run condition.** `DeclaredProfileTest` (or a new class) asserts `effective_close_profile` returns
`full` for a missing or unparseable `PLAN.md` and for `gate_n=None`, with the reason naming each.
