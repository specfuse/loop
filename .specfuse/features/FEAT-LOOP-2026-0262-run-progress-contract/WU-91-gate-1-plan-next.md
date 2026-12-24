---
id: FEAT-LOOP-2026-0262/G1-PLAN
type: plan-next
status: done
attempts: 1
planned_cost_usd: 6.00
model: opus
effort: high
gate_set: plannext
driver_version: 0.37.2
started_at: 2026-12-24T20:42:29.031661+00:00
duration_seconds: 480.958
cost_usd: 2.663144
input_tokens: 76
output_tokens: 42423
---

# G1-PLAN — draft gate 2

**Context.** Gate 2 is the plan, the stop point and the ETA. `PLAN.md`'s Notes carry its
sketch; this unit turns that into dispatchable work units, informed by what gate 1's
retrospective learned.

**Acceptance criteria.**

1. Gate 2's substantive work units are drafted into `PLAN.md`'s graph and written as
   `status: draft` files, and `GATE-02.md` gets its `feature_oracle`: the command that proves
   that on a three-gate fixture with gate 2 armed and gate 3 draft, STATUS.json's `plan`,
   `halt_at` and `eta.to` match what the driver then does (it stops for review after gate 2
   and arms nothing).
2. `GATE-02-REVIEW.md` is written (the review names the gate being drafted, not the one being
   closed), including an "if you check only three things" block.
3. The drafted units honour `PLAN.md` decision 2: the first unit pins today's stop and arm
   decisions with characterization tests before any extraction, and the extraction unit's
   escalation trigger is "a pinned decision changed". A unit that computes `halt_at` from a
   second copy of the rules is wrong rather than a variation.
4. The ETA unit ports the hub's estimator, keeps the backtest in the repo as a test or a
   script, and its acceptance criteria require the re-measured range on this repo's events to
   be reported in the close.
5. The open questions carried forward are named explicitly, including the one `PLAN.md`
   flags: whether `wall_seconds` should feed the ETA.

**Do not touch.** Gate 1's work units and their files. Gate 3's shape beyond what gate 2
constrains. Any source file under `specfuse/`.

**Verification.** `specfuse lint .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract`
exits 0.

**Escalation triggers.** If gate 1's retrospective says an existing field changed meaning, do
not draft consumers on top of it: escalate instead.
