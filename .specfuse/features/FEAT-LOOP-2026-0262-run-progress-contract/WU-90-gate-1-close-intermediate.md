---
id: FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE
type: close-intermediate
status: done
attempts: 1
auto_close_disabled: true
planned_cost_usd: 4.50
model: opus
effort: high
gate_set: plannext
driver_version: 0.37.2
started_at: 2026-12-24T20:31:40.629234+00:00
duration_seconds: 648.03
cost_usd: 2.855533
input_tokens: 80
output_tokens: 37360
---

# G1-CLOSE-INTERMEDIATE — close gate 1

**Context.** Gate 1 made STATUS.json a documented, versioned contract with identity fields, a
heartbeat for the whole run, and durations on three events. This unit folds the
retrospective, the durable lessons and the documentation pass into one session.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` carries a `## Gate 1` section recording what gate 1 actually proved,
   per Definition-of-done clause, and, the load-bearing one for this feature, **whether any
   existing STATUS.json key or event payload field changed name or meaning**. A clean answer
   is what lets the hub's reader switch to these fields; an unclean one stops gate 2.
2. That section includes a `## Cost analysis` heading. Cost is reconciled against each unit's
   `planned_cost_usd` and the per-attempt records in `events.jsonl`, not estimated.
3. The deferred-verification list names every acceptance criterion not verified in-loop, each
   with its reason and where it actually gets checked, or the explicit line
   `(nothing — every acceptance criterion was verified in-loop)`.
4. Any durable rule this gate surfaced is promoted to `.specfuse/LEARNINGS.md`.
5. `CHANGELOG.md`'s Unreleased section says what a coordinator can now rely on: the
   documented, versioned status file, its identity fields, the run-wide heartbeat and the
   dead-driver rule, and the event durations.
6. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Any source file under `specfuse/`: this unit closes a gate, it does not
implement. Other features' folders.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** If criterion 1's answer is that an existing key or field changed
meaning, stop and escalate rather than recording it and closing green: that finding breaks
this feature's report-only rule and the hubs' readers.
