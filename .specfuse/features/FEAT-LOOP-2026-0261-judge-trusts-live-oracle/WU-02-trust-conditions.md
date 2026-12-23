---
id: FEAT-LOOP-2026-0261/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
produces_driver_helper:
  - judge_close
produces:
  - specfuse/loop/judge.py
  - specfuse/loop/loop.py
  - tests/test_judge_driver_oracle_conditions.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T14:28:10.989815+00:00
duration_seconds: 253.053
cost_usd: 0.474976
input_tokens: 34
output_tokens: 16223
---

# T02 — trust only on the exact tree, a live environment and a pass

**Objective.** Replace T01's stub with the real decision: show the record only when the gate's
`oracle_env` is one the judge cannot enter, the driver's run passed, and the working tree is the
one it ran on; otherwise the judge gets today's prompt.

**Context.** `FEAT-LOOP-2026-0261/T02`; `GATE-01.md` clauses 1–3; PLAN.md decisions 2–5.
Surfaces:
- `specfuse/loop/judge.py`: `decide_driver_oracle(oracle_env, run_ok, run_tree_key,
  judge_tree_key) -> tuple[bool, str | None]` returning `(True, None)` or `(False, reason)` with
  the first failing reason, in this order: `no_oracle_run` (no record of the run),
  `no_oracle_env`, `env_reachable` (not in `JUDGE_UNREACHABLE_ORACLE_ENVS`), `oracle_failed`,
  `tree_changed`. `parse_judge_result` reads an optional `settled_by_driver_record:` line
  (comma-separated criteria, possibly empty) into the result, without changing how the verdict or
  findings are read.
- `specfuse/loop/loop.py`: a working-tree key function: HEAD's tree plus uncommitted changes,
  excluding `.specfuse/` (take `git stash create` when the tree is dirty, HEAD otherwise, and key
  on the resulting tree's top-level entries minus `.specfuse`, the way `_current_tree_hash`
  does). Record it when the close attempt's `feature_oracle` runs; compute it again just before
  `judge_close` dispatches; pass the decision's outcome to `build_judge_bundle`.

**Acceptance criteria.**

1. Red, then green: `tests/test_judge_driver_oracle_conditions.py` (new; classes
   `DecideTest`, `TreeKeyTest`, `PromptUnchangedWhenUntrustedTest`, `VerdictUnchangedTest`)
   fails on HEAD before the code and passes after it, together with
   `tests.test_judge_driver_oracle`, `tests.test_judge_module` and `tests.test_judge_close_path`.
2. `DecideTest` and `TreeKeyTest` (clauses 1, 2): each reason above, and the trusted case, from a
   table of inputs; the tree key is equal for two calls with no change in between, differs after
   an edit to a tracked file outside `.specfuse/`, and is equal after an edit inside `.specfuse/`.
3. `PromptUnchangedWhenUntrustedTest` and `VerdictUnchangedTest` (clauses 2, 3): for each
   untrusted reason, `judge_close` sends a prompt with no driver-record section, identical to the
   prompt for the same bundle without a record; a stub judge answering `not_met` still lowers a
   `met` close and `met` still agrees, with and without a trusted record; a result block with
   `settled_by_driver_record: T01#1, T02#3` parses to those two, and one without the line parses
   to an empty list with the same verdict and findings as on HEAD.

**Do not touch.** The `judged` payload (T03); `lint_plan.py`, templates and docs (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If `git stash create` is unusable in the driver's environment (it writes
objects but no ref; check it leaves `git stash list` unchanged), use an equivalent that writes no
ref and say which in the RESULT.
