---
id: FEAT-LOOP-2026-0263/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/loop.py
  - tests/test_unit_waits.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T18:56:40.030873+00:00
duration_seconds: 176.844
cost_usd: 0.585338
input_tokens: 46
output_tokens: 15694
---

# T02 — named wait checks from `verification.yml`

**Objective.** A unit can wait on `waits.check`, a name the driver resolves in `verification.yml`'s
`wait_checks:` and runs on its own until it exits 0.

**Context.** `FEAT-LOOP-2026-0263/T02`; `GATE-01.md` clause 2; PLAN.md decisions 2, 3 and 6. The
named-command precedent is `oracles:` in `.specfuse/verification.yml`, resolved by `prerun.py`
(`run_pre_dispatch`) against the config `load_verification()` in `loop.py` returns (reuse or extend that resolution; edit `prerun.py` only if needed): `wait_checks:` is a top-level
list of `{name, command, timeout_seconds?}` read the same way. The command never comes from the unit.
Run it from the repository root with its timeout, through an injectable runner the tests replace
(no real subprocess in tests beyond one `true`/`false` smoke case if the module's tests already do
that). Record the last run's time in front matter (`wait_checked_at`, single-line scalar) so `every`
holds across runs.

**Acceptance criteria.**

1. Red first: new classes in `tests/test_unit_waits.py` fail on HEAD: `CheckSatisfiesTest`,
   `CheckCadenceTest`, `CheckResolutionTest`.
2. `CheckSatisfiesTest`: a check whose runner returns 0 satisfies the wait (unit dispatched in the
   run); a non-zero exit or a timeout leaves it `waiting`; the command run is exactly the configured
   one, from the repository root, with `timeout_seconds` (default 300).
3. `CheckCadenceTest`: a check is not re-run before `wait_checked_at + every` (default 15 minutes);
   with `not_before` also set, no check runs before `not_before`.
4. `CheckResolutionTest`: a `check` name absent from `wait_checks:` blocks the unit
   (`blocked_human`) with a message naming the missing name; a unit's own text never reaches the
   runner.
5. `python3 -m unittest tests.test_unit_waits -b` passes, and so do the existing `prerun` test
   modules and `tests.test_human_work_unit`.

**Do not touch.** Sleeping and giving up (T03); lint of `wait_checks:` (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If `verification.yml` loading rejects an unknown top-level key, extend the
loader and say so rather than nesting `wait_checks` under another key.
