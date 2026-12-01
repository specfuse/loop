---
id: FEAT-LOOP-2026-0105/T04
type: implementation
status: done
attempts: 2
planned_cost_usd: 3.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
produces_driver_helper:
  - select_parallel_batch
duration_seconds: 1799.011
cost_usd: 1.303335
input_tokens: 16
output_tokens: 4045
---

# T04 — only safe units join a batch, and a batch fits the gate's budget

**Objective.** Turn Definition-of-done clause 5 green.

**Context.** `FEAT-LOOP-2026-0105/T04`; decision 5 in `PLAN.md`; the batch launcher in
`specfuse/loop/loop.py`. T01 admits any
`implementation` unit. This unit replaces that with `select_parallel_batch`, applying the four rules, in this order, applied to
the ready frontier in plan order:

- (a) type is `implementation` or a `qa_*` type;
- (b) no `produces:` path equals one already claimed by an earlier member;
- (c) no `produces:` path is on the driver surface: `driver_edit.is_driver_module_path`
  (reuse it; do not restate its path list);
- (d) the gate's remaining budget (`gate_budget_usd` minus `gate_spent_usd`) covers the summed
  `planned_cost_usd` of the members so far plus this unit; a unit without `planned_cost_usd`
  fails (d). With no `cost_budget_usd` on the gate, (d) always passes.

A unit failing a rule is left for the serial walk. Fewer than two members forms no batch. Write
one `parallel_batch` event per batch: `members` (WU ids) and `excluded` (a list of
`{wu_id, reason}`, reason one of `type`, `shared_produces`, `driver_surface`, `budget`).

- Remove the `unittest.skip` on `TestEligibility`. One case per rule, each paired with the
  one-field change that admits the unit (positive control), plus the single-eligible case.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestEligibility -b` fails with the
   skip removed on HEAD and passes after.
2. For each rule, the `parallel_batch` event's `excluded` names the unit with that reason, the
   unit's session ran alone (stub counter), and the paired control admits it.
3. A ready set where only one unit is eligible writes no `parallel_batch` event and creates no
   worktree.

**Do not touch.** The pre-dispatch budget brake's own predicate (`_should_halt_for_budget`);
the halt rule (T05); `driver_edit.py` itself.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If `planned_cost_usd` is absent on most units of a real feature, so
rule (d) would exclude nearly everything, block and say so rather than defaulting a cost.
