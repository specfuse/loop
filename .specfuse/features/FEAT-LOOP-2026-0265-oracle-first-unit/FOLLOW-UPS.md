<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0265

Three proof gaps. The unmodified code behaves as each `GATE-01.md` row says, so under "How a mutation
probe counts" none makes the verdict `not_met`; each is recorded so a test can close it. They come from
reading the tests against the flag-scope table, not from mutation probes (this close ran none).

### The callers that must keep `arming=False` are not asserted (clause 4)

**Tracked as #3970.**

**Criterion (verbatim).** "`lint()` called without `arming` (from `rearm.py`, `ids.py` and
`evaluate_fix_unit_insertion`) returns the same list as on HEAD."

**Evidence.** `grep -ln "oracle-reach\|oracle_reach\|arming=" tests/test_rearm*.py tests/test_ids*.py
tests/test_fix_unit_insertion_bookkeeping.py` matches no file (exit 1), so no test that runs one of those callers on a folder
with a definite finding. The only coverage is `ArmingFlagTest.test_no_finding_gives_equal_lists`, which
compares `lint(feature)` with `lint(feature, arming=True)` on a clean fixture, where the lists are equal
whatever the flag does. The code is right today: `rearm.py:354` calls `lint_plan.lint(feature_dir)`,
`ids.py:680` calls `lint_plan.lint(folder)` and `loop.py:2292` calls `_lint_impl(feature_dir)`, and
`git diff 061fd05d..HEAD --stat -- specfuse/` shows none of those files changed.

**Re-run condition.** A test builds the 0262 fixture (a definite finding present) and asserts that
`lint(feature)` returns no `ERROR:` for it and equals the list `lint(feature, arming=False)` returns,
and that a `rearm` of that folder and `ids`' repository lint do not report it as an error; a substitution
that made `arming` default to `True` then fails.

### The plan-next hook's event and `--closing` are not asserted (flag-scope table)

**Tracked as #3971.**

**Criterion (verbatim).** "driver plan-next hook (`plan_next_draft_lint` event) | definite, gate N+1
only | printed, event `blocking: false` as today" and "`specfuse lint --closing` | no | skips the
structural lint".

**Evidence.** `grep -rn "plan_next_draft_lint" tests/` finds one hit, the event-type list in
`tests/test_validate_event_driver_types.py`; no test drives the hook with a definite finding. No test
runs `lint_plan --closing` on a folder with a finding and asserts no oracle-reach line. The code is right
today: `loop.py:18301-18321` prints each warn and appends an event with `"blocking": False`, and
`lint_plan.main` returns `main_closing(feature_dir)` before it calls `lint()`.

**Re-run condition.** A test runs the plan-next pass on a fixture whose next gate has a definite finding
and asserts the printed `WARN (plan-next-draft lint)` line and one `plan_next_draft_lint` event whose
payload has `blocking: False` and the finding in `warns`; a second asserts `lint_plan <folder> --closing`
prints no oracle-reach line on the 0262 fixture.

### The per-attempt oracle run is not pinned as untouched (flag-scope table)

**Tracked as #3972.**

**Criterion (verbatim).** "`verify()` per-attempt oracle run | not reached | unchanged".

**Evidence.** No test asserts it. `git diff 061fd05d..HEAD --stat -- specfuse/` does not list `loop.py`,
so `verify()` is unchanged; a future change that lets `verify()` call the oracle-reach check would not
fail any oracle-reach test.

**Re-run condition.** A test (or a grep-based structural assertion, as `tests/test_judge_path_registry.py`
does for module lists) asserts that `loop.verify` does not import or call `oracle_reach`.
