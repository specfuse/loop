---
id: FEAT-LOOP-2026-0262/G3-CLOSE
type: close
status: draft
attempts: 0
auto_close_disabled: true
planned_cost_usd: 5.00
model: opus
effort: high
gate_set: plannext
---

# G3-CLOSE — close the feature

**Context.** Placeholder for the terminal close. Gate 2's `plan-next` inserts gate 3's
substantive units before it and updates `depends_on`.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` carries a `## Gate 3` section recording what gate 3 proved, per
   criterion, and how handoff item 7 (Herdr state without a TTY) shipped: a driver
   relaunch through `hc run`, or a documented `hc run` command, and why.
2. That section includes a `## Cost analysis` heading, reconciled against `planned_cost_usd`
   and `events.jsonl`.
3. The deferred-verification list names every criterion not verified in-loop, or the explicit
   line `(nothing — every acceptance criterion was verified in-loop)`.
4. `CHANGELOG.md`'s Unreleased section says what a coordinator can now rely on from gate 3.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Any source file under `specfuse/`.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** If any verdict path was found reading what this feature writes,
stop and escalate.
