---
id: FEAT-LOOP-2026-0105/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
produces_driver_helper:
  - prepare_unit_dispatch
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T04:55:33.142649+00:00
duration_seconds: 1141.192
cost_usd: 0.651358
input_tokens: 4
output_tokens: 1170
---

# T02 — a batched session gets the same prompt and pre-created files as a serial one

**Objective.** Turn Definition-of-done clause 3 green.

**Context.** `FEAT-LOOP-2026-0105/T02`; decision 2 in `PLAN.md`. `execute_unit_attempt` builds
the prompt before it calls `dispatch`: `run_pre_dispatch` (`prep`/`oracles`), the oracle capture
appended to `wu.body`, `precreate_dispatch_skeleton`, and the re-verification worklist. A
batched session starts before the serial walk reaches the unit, so those steps must run for it
first, with their file writes landing in the member's worktree and the prompt built the same
way. A `prep` halt on a member removes it from the batch and lets the serial walk reach the
same `prep_halted` outcome it reaches today.

- In `specfuse/loop/loop.py`, factor the pre-dispatch steps into `prepare_unit_dispatch` so
  the serial path and the batch launcher call one function; do not copy them (state the
  `grep -c "precreate_dispatch_skeleton(" specfuse/loop/loop.py` count before and after).
- Remove the `unittest.skip` on `TestSamePrompt` and implement it: a unit with an `oracles:`
  capture, a worklist and a skeleton; the prompt string the batched stub receives equals the
  one the serial stub receives on the same tree, and the set of pre-created paths (with
  contents) in the worktree equals the set in the main tree.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestSamePrompt -b` fails on HEAD
   (skipped counts as not passing: run it with the skip removed first and record the failure)
   and passes after.
2. A member whose `prep` halts: no session is started for it, and its outcome is
   `prep_halted` with the same payload as the serial run.

**Do not touch.** The other skipped classes; `prerun.py`'s behaviour; the prompt preamble text.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If an `oracles:` command must run in the main tree to produce the same
capture (it reads state a worktree does not have), block and name the command.
