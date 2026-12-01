---
id: FEAT-LOOP-2026-0254/T13
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.75
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - show_narrow
  - _run_gate
runs_tests:
  - tests/test_caller_check_ratchet.py
  - tests/test_pin_marker_spawn_sites.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-30T12:58:47.472229+00:00
duration_seconds: 109.116
cost_usd: 0.333581
input_tokens: 20
output_tokens: 5503
---

# T13 — `--show-narrow` prints the command `_run_gate` actually runs

**Objective.** Discharge #3660: turn Definition-of-done clause 7 ("prints … the exact command
`verify()` would run") green for a gate whose command uses `{feature_dir}`.

**Context.** `FEAT-LOOP-2026-0254/T13`; `FOLLOW-UPS.md` "T04#2". This unit edits
`specfuse/loop/loop.py` and `tests/test_declared_test_selection.py`; it creates neither.
`show_narrow()` (around line 8636) prints `gate["command"]` as resolved by
`_resolve_attempt_narrow_gates`, but `_run_gate()` (around line 7247) then replaces
`{feature_dir}` with the feature folder and applies `normalize_interpreter` before running it.
`verification.yml.example` documents `{feature_dir}`, so a preview of such a gate prints the
literal placeholder while the runner receives the path.

The fix is one shared private helper (for example `_gate_shell_command(gate, feature_dir)`
returning the substituted, normalized string) that `_run_gate` and `show_narrow` both call, so
the two cannot drift. Keep it private (leading underscore); a new public function trips
`tests.test_caller_check_ratchet` (see `LEARNINGS-pending.md`, T04H).

**Acceptance criteria.**

1. A new test in `TestShowNarrow` (`tests/test_declared_test_selection.py`) runs the existing
   `_assert_preview_matches_verify` flow with a `tests` gate whose `narrow_command` is
   `"<runner> --report {feature_dir}/r {selected_test_modules}"`, and asserts the printed line
   equals `tests: ` plus the command whose argv the stub runner recorded, with the feature
   folder's real path in place of `{feature_dir}`. It fails on HEAD (record its name and the
   failing line in the RESULT's notes) and passes after.
2. `test_preview_of_a_narrowed_tree` and `test_preview_of_a_fallback_tree` pass unchanged.
3. `_run_gate`'s behaviour is unchanged: the same string reaches `subprocess`.
4. `python3 -m unittest tests.test_declared_test_selection tests.test_caller_check_ratchet tests.test_pin_marker_spawn_sites tests.test_run_gate_result_wiring -b` passes.

**Do not touch.** Selection rules (T01–T09). Docs. `_miniyaml.py`.

**Verification.** The narrow tier for `implementation`, plus AC4's command. Never run the full
test command or any `tier: broad` gate yourself, and run every check in the foreground: a
session that ends while waiting on a background command reports nothing.

**Escalation triggers.** If any caller relies on `show_narrow` printing the unsubstituted
template, block and name it.
