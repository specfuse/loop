---
id: FEAT-LOOP-2026-0262/G2-PLAN
type: plan-next
status: done
attempts: 1
planned_cost_usd: 6.00
model: opus
effort: high
gate_set: plannext
driver_version: 0.37.2
started_at: 2026-12-24T23:43:24.110121+00:00
duration_seconds: 711.629
cost_usd: 3.758639
input_tokens: 108
output_tokens: 56905
---

# G2-PLAN — draft gate 3

**Context.** Gate 3 is the push surfaces: `progress.event_command`, `--watch --json`, and Herdr
state without a TTY through `hc run` (PLAN decision 4). `PLAN.md`'s Notes carry its sketch;
this unit turns that into dispatchable work units, informed by gate 2's retrospective.

**Acceptance criteria.**

1. Gate 3's substantive work units are drafted into `PLAN.md`'s graph before `G3-CLOSE`, written
   as `status: draft` files, `G3-CLOSE`'s `depends_on` is updated, and `GATE-03.md` gets its
   Definition of done and `feature_oracle`.
2. `GATE-03-REVIEW.md` is written (it names gate 3, the gate being drafted), including an "if
   you check only three things" block.
3. The drafted units honour what gate 2 fixed: a "gate reached" or "stop" notification that
   reports where the run stops next reads `halt_at` (or calls `stop_rules`); it does not derive
   the stop again.
4. The unit for item 7 picks between a driver relaunch through `hc run` and a documented
   command (PLAN decision 4), and says why; the open question of whether the parent tab rolls
   up a sub-terminal's blocked state is carried as a named check.
5. Open questions carried forward from gate 2 are named explicitly.

**Do not touch.** Gate 1's and gate 2's work units and their files. Any source file under
`specfuse/`.

**Verification.** `specfuse lint .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract`
exits 0.

**Escalation triggers.** If gate 2's retrospective says a pinned decision or an existing field
changed meaning, do not draft consumers on top of it: report a fenced `result` block
(`status: blocked`) instead.
