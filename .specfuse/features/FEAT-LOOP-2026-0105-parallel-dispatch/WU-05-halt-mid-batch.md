---
id: FEAT-LOOP-2026-0105/T05
type: implementation
status: done
attempts: 1
effort: high
planned_cost_usd: 4.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
model: sonnet
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T07:12:43.224596+00:00
duration_seconds: 1234.807
cost_usd: 1.319645
input_tokens: 14
output_tokens: 4637
---

# T05 — a halt judges the rest of the batch first; an interrupt keeps the work

**Objective.** Turn Definition-of-done clause 6 green.

**Context.** `FEAT-LOOP-2026-0105/T05`; decision 4 and the drafter's interrupt choice in
`PLAN.md`. In the serial walk in `specfuse/loop/loop.py`, several branches end the run with `return 1` (an agent-reported
block, a spin, an escalation after `max_attempts`, the human-unit halt, the driver-restart
halt). Mid-batch, a `return 1` would strand members whose sessions already ran.

- When a member's judging ends in a halt, record the halt, keep walking the batch's remaining
  members through the ordinary judging path (each gets its own `attempt_outcome`, and a member
  that passes is squashed), then return 1. The halt's escalation message and event are the
  same as today's; add the other members' outcomes to the printed summary.
- The budget brake (`_should_halt_for_budget`) is checked before a batch launches, not between
  members of a running batch.
- On `KeyboardInterrupt` (or any exception escaping the batch): terminate the running session
  processes, then for each member save its worktree's changes with `save_attempt_work` to
  `attempt_work_ref(<WU-ID>, <attempt>)` (both landed with #3657; if `HEAD` lacks them, block),
  then let T06's cleanup remove the worktrees, then re-raise.
- Remove the `unittest.skip` on `TestHaltFinishesBatch`: (i) member 1 blocks, members 2 and 3
  pass: both are squashed and `done`, member 1 is `blocked_human`, `loop.run()` returns 1;
  (ii) a gate budget that admits a first batch but not a second: the second never launches;
  (iii) a stub raising `KeyboardInterrupt` in one member while another's session is mid-sleep:
  both members' work is readable from their refs, no worktree remains.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestHaltFinishesBatch -b` fails
   with the skip removed on HEAD and passes after.
2. Case (i)'s `events.jsonl` holds one `human_escalation` (member 1) and a passing
   `attempt_outcome` for members 2 and 3, written before the run returned.
3. Case (iii): `git show refs/specfuse/attempts/<WU-ID>/1:src/<unit>.py` succeeds for each
   member that had written its file.

**Do not touch.** The halt branches' escalation text and event payloads beyond adding the
batch summary; T06's cleanup (call it, do not duplicate it).

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If a halt branch mutates gate or plan state that a later member's
judging would read wrongly (for example a fix-unit insertion rewriting `PLAN.md` mid-batch),
block and name the branch rather than choosing an order.
