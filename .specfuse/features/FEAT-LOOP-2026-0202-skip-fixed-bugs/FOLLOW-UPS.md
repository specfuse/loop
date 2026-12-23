<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0202

Proof gaps with correct code (`GATE-01.md`, "How a mutation probe counts"). None changes the
verdict.

### No test fails when a merge at the labelling instant counts as a fix (clauses 1, 2)

**Tracked as #3811.**

**Criterion (verbatim).** "merged after the latest `labeled` event applying `triage:bug`"

**Evidence.** In a copy of the tree, replacing `merged_at <= labelled_at` with
`merged_at < labelled_at` in `_merged_fix_from_timeline` leaves `tests.test_bug_lane_skip_fixed` and
`tests.test_bug_lane_skip_labels` passing (exit 0). The unmodified code treats an equal timestamp
as not after.

**Re-run condition.** A `NotAFixTest` case whose merge time equals the labelling time dispatches.

### No test fails when the escalation outcome reports a non-zero `cost_usd` (clause 1)

**Tracked as #3812.**

**Criterion (verbatim).** "`spend` and `cost_usd` (if present) are zero"

**Evidence.** In a copy of the tree, adding `cost_usd=1.0` to the `ActionOutcome` that
`BugsProvider.execute` returns for a merged fix leaves both modules passing (exit 0).
`_assert_escalates` checks `spend` only. The unmodified code leaves `cost_usd` at its default `0.0`.

**Re-run condition.** `_assert_escalates` asserts `outcome.cost_usd == 0`.

### No test fails when `advertise` fetches the timeline (clause 3)

**Tracked as #3813.**

**Criterion (verbatim).** "The timeline is fetched at most once per issue per provider instance,
however many times `execute` or `advertise` runs."

**Evidence.** In a copy of the tree, adding a `gh api` timeline call per issue in
`BugsProvider.advertise` leaves both modules passing (exit 0). `TimelineCachedTest` calls `execute`
twice and never `advertise`. The unmodified `advertise` makes no timeline call.

**Re-run condition.** A test runs `advertise` and `execute` on one provider and asserts at most one
timeline call.
