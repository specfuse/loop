<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0271

None of these makes a clause `not_met`: each is a proof gap or a known gap beyond the clauses, found with the
unmodified code and docs behaving as the clause says (`GATE-01.md`, "How a mutation probe counts").

### Clause 5's test checks names anywhere in a file, not what the clause says about where

**Tracked as #3989.**

- **Criterion:** "`docs/methodology.md` §2.1 lists `cost_settled_through` as driver-owned. Its per-attempt
  outcome section names `usage_partial` and its three reasons. Its re-arm section names the new
  `task_completed` fields and the recovery. `close-discipline.md` tells a close to name partial attempts and
  not present an unread figure as the spend."
- **Evidence:** `UnitCostDocsTest` (`tests/test_unit_cost_docs.py`) asserts that each name occurs somewhere
  in the file: `cost_settled_through` is not checked to be in §2.1 (it is, at `docs/methodology.md:192`),
  `recovered_attempts` is not in the tuple (it is named at line 724), and the close rule is checked for
  `## Recorded cost` and `usage_partial`, not for the sentence that an unread figure is not the spend
  (it is there, `.specfuse/rules/close-discipline.md` line 95 on). A read found each as the clause says;
  replacing that sentence with an unrelated one would leave the test green.
- **Re-run condition:** the test asserts each name inside its section (split on the heading) and asserts the
  close rule's sentence, and fails when either is removed in a scratch copy.

### The unplanned-contract-change halt records no `attempt_outcome`, so its cost is in no event

**Tracked as #3990.**

- **Criterion:** clause 2, "`cumulative_cost_usd` equals the sum of `cost_usd` over the unit's
  `attempt_outcome` events", and clause 4, "`cost.unit_cost_rows` returns the same figures".
- **Evidence:** T02's forward note (`work/FEAT-LOOP-2026-0271_T02/attempt-1.result.md`): the halt emits no
  `attempt_outcome` for its attempt. The invariant holds over events by construction, so the attempt's cost
  is missing from `task_completed`, the frontmatter after a fold, and `## Recorded cost` alike. This is not
  in PLAN.md decision 9, and no test asserts it either way.
- **Re-run condition:** either the halt emits an `attempt_outcome` carrying the attempt's cost, with a test
  that drives the halt and re-checks the invariant, or decision 9 lists it as a known limit and a test pins
  that it emits none.

### The flag-scope rows that say "not affected" or "input only" have no test

**Tracked as #3991.**

- **Criterion:** `GATE-01.md` flag-scope table, rows `judge session usage`, `specfuse/agent/invoke.py parser`,
  `cost.wu_lifetime_cost_usd`/gate budget brake/`arm_eval`, `fold_cumulative_on_rearm` (direct) and
  `gate_eval` per-unit cost ratio.
- **Evidence:** no test in the feature's modules asserts these rows (`RETROSPECTIVE.md`, flag-scope table).
  The one that matters most is `gate_eval`: the plan's decision 5 says its ratio now reads a frontmatter
  `cost_usd` that includes a recovered attempt, and the oracle asserts the frontmatter figure
  (`DeadProcessCostRecoveredTest`) but no test runs `gate_eval` over it. The rest are "unchanged" claims
  that the existing suites pass over.
- **Re-run condition:** a test builds a unit with a recovered dead attempt whose total exceeds its
  `planned_cost_usd` and asserts `gate_eval` turns auto-close off for it; the other rows are optional.
