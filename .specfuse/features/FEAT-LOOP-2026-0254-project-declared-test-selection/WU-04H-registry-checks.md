---
id: FEAT-LOOP-2026-0254/T04H
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.00
produces:
  - specfuse/loop/loop.py
  - tests/test_changed_file_test_selection.py
produces_driver_helper:
  - attempt_changed_paths
  - resolve_narrow_selection
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-29T01:03:02.350594+00:00
duration_seconds: 137.326
cost_usd: 0.306954
input_tokens: 20
output_tokens: 4566
---

# T04H — the new selection code passes the suite-wide registry checks

**Objective.** Turn `tests.test_caller_check_ratchet` and `tests.test_pin_marker_spawn_sites`
green again. Both broke on code T03 and T04 added; neither module is in any unit's narrow
selection, so only the full suite saw them (T05 found them and blocked).

**Context.** `FEAT-LOOP-2026-0254/T04H`, a hygiene unit inserted after T05 blocked
(`agent_reported_blocked`); LEARNINGS `[FEAT-LOOP-2026-0247/G1-CLOSE]`. The two failures, as
the full suite reports them on this branch:

- `test_pin_marker_spawn_sites.test_non_git_spawns_pass_an_explicit_env`: the
  `subprocess.run(argv, capture_output=True, check=True)` in `attempt_changed_paths` in
  `specfuse/loop/loop.py` passes no `env=`. The check cannot see that `argv` is a git
  command, and every spawn must keep the build-pin marker out of the child.
- `test_caller_check_ratchet.NoNewUnwiredSymbols`: `resolve_narrow_test_selection` has no
  caller outside `tests/` since T04 moved every driver call site to
  `resolve_narrow_selection(...)`. Its one test reference is in
  `tests/test_changed_file_test_selection.py`.

**Acceptance criteria.**

1. Both modules fail on HEAD (record the two failing test names in the RESULT's notes) and
   pass after: `python3 -m unittest tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites -b`.
2. The spawn in `attempt_changed_paths` passes `env=child_env_without_pin_marker()`; nothing
   else about that call changes.
3. `resolve_narrow_test_selection` is removed from `specfuse/loop/loop.py`, not added to
   `BASELINE`: it is a one-line wrapper with no caller. The test that called it in
   `tests/test_changed_file_test_selection.py` asserts the same values through
   `loop.resolve_narrow_selection(...).modules`. The two comments in `loop.py` naming the
   removed function name `resolve_narrow_selection` instead. `grep -rn
   "resolve_narrow_test_selection" specfuse tests --include=*.py` prints nothing.
4. `python3 -m unittest tests.test_changed_file_test_selection tests.test_declared_test_selection tests.test_narrow_fallback_warning tests.test_run_gate_result_wiring -b` passes.

**Do not touch.** Selection rules and the `selection` record (T01–T04). Docs (T05).
`tests/test_caller_check_ratchet.py` and `tests/test_pin_marker_spawn_sites.py` themselves.

**Verification.** The narrow tier for `implementation`, plus AC1's and AC4's commands.

**Escalation triggers.** If another driver site or test outside `tests/` calls
`resolve_narrow_test_selection` (the umbrella repo, a skill, a script), block and name it
rather than removing the function.
