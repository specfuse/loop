---
id: FEAT-LOOP-2026-0272/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
effort: high
produces:
  - specfuse/loop/close_profile.py
  - specfuse/loop/lint_plan.py
  - tests/test_close_profile_resolution.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:27:57.596707+00:00
duration_seconds: 77.536
cost_usd: 0.329085
input_tokens: 26
output_tokens: 9424
---

# T02 — the declared key, its lint, and the one-line display

**Objective.** `close_profile:` in PLAN frontmatter is a closed set the lint enforces, it overrides
the `initiative:` default in both directions, and one command prints the effective profile and why.

**Context.** `FEAT-LOOP-2026-0272/T02`; `GATE-01.md` clause 1 and the CLI half of clause 7; PLAN.md
decisions 1, 2, 16, 22. T01's `close_profile.py` resolves only the default; add `CLOSE_PROFILES`,
`CLOSE_PROFILE_KEY` and `declared_close_profile(plan_fm)` returning the profile and its source
(`explicit`, `initiative`, `default`), and make `effective_close_profile` use it. An explicit value
outside the set resolves to `full` at runtime (fail toward today's ceremony); the lint is where it
is reported. In `specfuse/loop/lint_plan.py`, `_lint_impl` validates `status` against
`VALID_FEATURE_STATUS` near its top: add the `close_profile` check beside it (present → a string in `CLOSE_PROFILES`, else one error
naming the allowed set). CLI: `python3 -m specfuse.loop.close_profile <feature-dir> [--gate N]`
(default: the first gate not `passed`) prints one line, e.g.
`close profile: light (initiative INIT-2026-0001; gate 1 on plan)`, exit 0; exit 2 on a missing
PLAN.md. Test patterns: `tests/test_lint_plan_errors.py`.

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_resolution.py::DeclaredProfileTest::test_explicit_full_overrides_initiative`
   (new) fails on HEAD.
2. `DeclaredProfileTest`: no key + `initiative:` → `light`/`initiative`; no key, or an empty
   `initiative:` → `full`/`default`; `close_profile: full` with `initiative:` → `full`/`explicit`;
   `close_profile: light` without it → `light`/`explicit`. `LintKeyTest`: `full` and `light` lint
   clean; `close_profile: medium` and `close_profile: 1` are each one error naming
   `['full', 'light']`; this feature's own folder still lints clean. `CliTest`: the CLI's line names
   the profile and the source, and names the off-plan reason for a gate with a `replan` event.
3. The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
   `tests.test_lint_plan_errors`, `tests.test_lint_plan_contract_fields`,
   `tests.test_lint_planning_sections`.

**Do not touch.** `closing_requirements.py`, `lint_closing.py` and the driver module (T01, T03);
skills and docs (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** If `lint_plan` cannot import `close_profile` without importing the driver
module (import cost or a cycle), keep `CLOSE_PROFILES` in `closing_requirements.py` and import it from
both, and say so. If an existing feature folder in this repository fails the new check, block naming
it.
