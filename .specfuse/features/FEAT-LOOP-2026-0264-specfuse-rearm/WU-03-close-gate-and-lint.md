---
id: FEAT-LOOP-2026-0264/T03
type: implementation
status: done
attempts: 2
planned_cost_usd: 3.00
produces:
  - specfuse/loop/rearm.py
  - tests/test_rearm_close_gate.py
  - tests/test_rearm_oracle.py
duration_seconds: 120.367
cost_usd: 0.444525
input_tokens: 36
output_tokens: 9948
re_arm_history:
  -
    timestamp: 2026-12-29T01:34:58+00:00
    prior_status: blocked_human
    prior_attempts: 2
    prior_cost_usd: 0.583682
    prior_duration_seconds: 161.169
    reason: "lint always run and it provides realistic tests"
re_arm_count: 1
cumulative_cost_usd: 0.583682
cumulative_duration_seconds: 161.169
cumulative_input_tokens: 44
cumulative_output_tokens: 15059
cumulative_attempts: 2
folded_through_re_arm: 1
model: sonnet
effort: medium
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T02:27:17.022209+00:00
produces_dropped:
  - path: tests/test_rearm_refusals.py
    reason: "its refusal cases exit before the lint step, so its fixtures needed no lint-clean change. All of its tests pass unchanged against the new rearm.py (`python3 -m unittest tests.test_rearm_close_gate tests.test_rearm_refusals tests.test_rearm_oracle tests.test_rearm_clears_close_verdict -b` gives 28 tests, OK)."
---

# T03 — a re-armed close loses its verdict, the gate reopens, the feature is linted

**Objective.** Re-arming a `close` / `close-intermediate` unit removes `verdict:` in the same write,
an `awaiting_review` gate goes back to `open`, and the command lints the feature before printing the
resume command.

**Context.** `FEAT-LOOP-2026-0264/T03`; `GATE-01.md` clause 3; PLAN.md decisions 3 and 4,
assumption A3 (a `done` close is re-armable); issue #3837 (a hand re-arm kept a judge-lowered
`verdict: not_met`; T01 already proves the `prior_status: done` trap). The driver clears the verdict again at
dispatch (`fold_cumulative_on_rearm`, #3826, `tests/test_rearm_clears_close_verdict.py`); this
makes `specfuse/loop/rearm.py` remove the key at re-arm time so the file is right before any run. The gate is the `GateNode`
from `loop.load_graph` whose refs hold the unit; its file gets one write setting `status: open`
only when it reads `awaiting_review`. Lint: `specfuse.loop.lint_plan.lint(feature_dir)` after the
writes; no errors → exit 0 and print the resume command; errors → print them, say the re-arm was
written, withhold the resume command, exit 1. `--dry-run` (T02) also lists the verdict removal and
the gate change and still writes nothing.

**Acceptance criteria.**

1. Red first: `tests/test_rearm_close_gate.py::CloseVerdict::test_done_close_loses_verdict` (new)
   fails on HEAD and passes after this unit's edits.
2. `CloseVerdict`: a `done` close with `verdict: not_met` and a `blocked_human` `close-intermediate`
   with a verdict each end with no `verdict` key in `read_frontmatter`, re-armed in one write.
3. `GateReopen`: an `awaiting_review` gate ends `open`; an `open` gate file is byte-identical
   afterwards; `--dry-run` names the gate change and writes nothing.
4. `LintAfterRearm`: a clean fixture exits 0 with the resume command; a fixture with a lint error
   elsewhere in the feature exits 1, prints the error and omits the resume command.

**Do not touch.** `specfuse.loop.loop` (the driver's fold is out of scope, decision 8),
`specfuse/loop/lint_plan.py`, both skill copies and `docs/` (T05). The T01/T02 test modules are
open to this unit except their assertions: change only their fixtures, so that each fixture feature
lints clean (every unit's five body sections, one terminal `close` unit, a `feature_oracle` on the
gate) (operator decision at re-arm: option 1, the lint keeps running by default).

**Verification.** The narrow tier for `implementation`, plus `python3 -m unittest tests.test_rearm_close_gate
tests.test_rearm_refusals tests.test_rearm_oracle tests.test_rearm_clears_close_verdict -b`.

**Escalation triggers.** If `lint_plan.lint` rejects a correctly re-armed fixture (for example a
close at `pending` with no verdict), block naming the lint message: that is a lint rule to discuss,
not one to edit here.
