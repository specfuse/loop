---
id: FEAT-LOOP-2026-0266/T02
type: implementation
status: done
planned_cost_usd: 3.50
effort: high
produces_driver_helper:
  - _reuse_tree_key
  - _gate_set_digest
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/changelog_fragments.py
  - tests/test_reuse_tree_key.py
  - tests/test_close_suite_oracle.py
runs_tests:
  - tests/test_gate_broad_run.py
  - tests/test_gate_timings.py
  - tests/test_baseline_persistence.py
  - tests/test_red_baseline_never_reused.py
  - tests/test_judge_driver_oracle_conditions.py
  - tests/test_changelog_fragments.py
  - tests/test_caller_check_ratchet.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:23:14.248861+00:00
attempts: 1
duration_seconds: 197.779
cost_usd: 0.510161
input_tokens: 36
output_tokens: 14333
---

# T02 — the reuse key ignores the close's changelog and moves with the gate set

**Objective.** A re-close whose only changes are under `.specfuse/` or in the changelog paths the
project's mode writes reuses the broad run and the close suite; a change to the gate set re-runs
them.

**Context.** `FEAT-LOOP-2026-0266/T02`; `GATE-01.md` clause 3; PLAN.md decisions 2, 11–15, 17. In
`specfuse/loop/changelog_fragments.py` add `written_paths(repo_root)`: `(FRAGMENT_DIR,)` when
`layout.load(root).changelog.mode == "fragments"`, else `(CHANGELOG_FILE,)`. In `loop.py` factor the
`git ls-tree` loop `_current_tree_hash` and `_working_tree_key` share into one helper taking the
names to drop, and add `_reuse_tree_key()` dropping `.specfuse` plus `written_paths(REPO_ROOT)`;
`_current_tree_hash` and `_working_tree_key` return what they return on HEAD. Add
`_gate_set_digest(gate_set)` (SHA-256 over the run-order `(name, command)` pairs). `broad_run:`
and `close_suite:` gain `gate_set` (and `broad_run:` gains `duration_seconds`); both check
functions key on `_reuse_tree_key()` and the digest, and a record without `gate_set` is not reused.
`broad_run_result.tree` carries the record's key. Tests that patch `_current_tree_hash` around
`gate_broad_run_check` (`tests/test_gate_timings.py::…test_unchanged_tree_broad_skip_emits_none`)
patch `_reuse_tree_key` instead: a seam move, not a behaviour change.

**Acceptance criteria.**

1. Red first: `tests/test_reuse_tree_key.py::ReuseTreeKeyTest::test_changelog_only_change_keeps_the_key`
   (new) fails on HEAD.
2. `ReuseTreeKeyTest`: in `single` mode a commit touching only `CHANGELOG.md`, and in `fragments`
   mode one adding only a `changelog.d/` fragment, leave `_reuse_tree_key()` unchanged while
   `_current_tree_hash()` changes; a commit to `src/` changes it; every path `written_paths`
   returns, in both modes, contains no `/`. `GateSetKeyTest`: changing the close gate's command
   makes `gate_close_suite_check` run again; a `broad_run:` record without `gate_set` is re-run.
3. `tests/test_close_suite_oracle.py` gains `ChangelogOnlyReCloseTest`: after a first close, a
   commit written by `changelog_fragments.add` leaves the counter unchanged at the next
   `pre_close_verification`; the module's T01 classes still pass.
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** The baseline record's key and the changed-file map's `tree` (decision 11); reuse
events and the halt (T03); prompt and judge (T04); `order_gate_set` (T05).

**Verification.** The narrow tier for `implementation`;
`python3 -c "from specfuse.loop.changelog_fragments import written_paths"`.

**Escalation triggers.** If a baseline or driver-oracle test fails, `_current_tree_hash` or
`_working_tree_key` changed: undo that, never the test. If `written_paths` or `_reuse_tree_key` is
absent from the files you edited, emit `status: blocked`.
