---
id: FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE
type: close-intermediate
status: done
attempts: 1
auto_close_disabled: true
planned_cost_usd: 4.50
model: opus
effort: high
gate_set: plannext
driver_version: 0.37.2
started_at: 2026-12-24T23:02:34.355372+00:00
duration_seconds: 2448.577
cost_usd: 4.986561
input_tokens: 170
output_tokens: 58680
---

# G2-CLOSE-INTERMEDIATE — close gate 2

**Context.** Gate 2 put `plan`, `halt_at` and `eta` in STATUS.json, with `halt_at` computed
by the driver's own stop rules (extracted in T05 after T04 pinned them) and the ETA ported from
the hub and re-measured here. This unit folds the retrospective, the durable lessons and the
documentation pass into one session.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` carries a `## Gate 2` section recording what gate 2 actually proved,
   per Definition-of-done clause in `GATE-02.md`, and answering two load-bearing questions:
   **did any pinned decision change** (`tests/test_halt_decisions_pinned.py` byte-identical
   from T04's squash to this close, read from the gate diff), and **did any existing
   STATUS.json key or event payload field change name or meaning**.
2. The section reports the ETA backtest re-measured on this repo's events, copied from T07's
   result notes and re-run here with `python3 scripts/eta_backtest.py`: point count, median
   actual/estimate, the 25th/75th percentiles, the adopted `ETA_LOW`/`ETA_HIGH` against the
   hub's ×0.66/×1.44, and the `wall_seconds` section's count or verdict.
3. That section includes a `## Cost analysis` heading, reconciled against each unit's
   `planned_cost_usd` and `events.jsonl`, not estimated.
4. The deferred-verification list names every acceptance criterion not verified in-loop, each
   with its reason and where it actually gets checked, or the explicit line
   `(nothing — every acceptance criterion was verified in-loop)`.
5. Each open question in `GATE-02.md` is answered or carried to gate 3 by name.
6. Any durable rule this gate surfaced is promoted to `.specfuse/LEARNINGS.md`, and
   `changelog.d/` fragments say what a coordinator can now rely on: `plan`, `halt_at` (the
   stop reached if every remaining unit passes; what it does not predict) and `eta`.
7. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Any source file under `specfuse/`: this unit closes a gate, it does not
implement. Other features' folders.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** If criterion 1 finds a pinned decision changed, or an existing key or
field changed meaning, stop and escalate rather than recording it and closing green: report a
fenced `result` block (`status: blocked`).
