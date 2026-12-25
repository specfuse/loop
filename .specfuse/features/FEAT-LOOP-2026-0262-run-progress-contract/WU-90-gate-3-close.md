---
id: FEAT-LOOP-2026-0262/G3-CLOSE
type: close
status: done
attempts: 1
auto_close_disabled: true
planned_cost_usd: 5.00
model: opus
effort: high
gate_set: plannext
judge_edit_acknowledged:
  paths:
    - .specfuse/verification.yml
    - produces_driver_helper
    - specfuse/loop/agent_policy.py
    - specfuse/loop/arm_eval.py
    - specfuse/loop/loop.py
    - specfuse/loop/stop_rules.py
  reason: "I am fine with the information provided and the proposed plan"
driver_version: 0.37.2
started_at: 2026-12-25T23:28:30.732748+00:00
verdict: met
duration_seconds: 757.143
cost_usd: 4.737371
input_tokens: 148
output_tokens: 53268
---

# G3-CLOSE — close the feature

**Context.** Terminal close of gate 3 (T08–T12; `GATE-03.md`). Gate 2's `plan-next` drafted
the gate and set this unit's `depends_on`. The `judge_editing_terminal` stop is expected before
this unit (T08, T09 edit judge modules); the operator acknowledges it here.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` carries a `## Gate 3` section recording what gate 3 proved, per
   criterion, and how handoff item 7 (Herdr state without a TTY) shipped: a documented
   `hc run` command, not a relaunch (T11's reasons). It records checks H1 and H2
   (`GATE-03.md`): what was observed, by whom and when, or each under "not verified".
2. That section includes a `## Cost analysis` heading, reconciled against `planned_cost_usd`
   and `events.jsonl`.
3. The deferred-verification list names every criterion not verified in-loop, or the explicit
   line `(nothing — every acceptance criterion was verified in-loop)`.
4. `CHANGELOG.md`'s Unreleased section says what a coordinator can now rely on from gate 3.
5. The section answers: did any pinned decision change (T08's SHA-256 of
   `tests/test_halt_decisions_pinned.py` before and after), and did any existing STATUS.json
   key or event payload field change name or meaning, read from the driver diff, not from the
   units' reports.
6. It reports a live reading: this close's own `work/STATUS.json` read during its attempt
   shows `halt_at` not `blocked` and, where samples allow, a non-null `eta`; and the re-run
   `python3 scripts/eta_backtest.py` (point count, median, quartiles, `wall_seconds` count).
7. It names which branch T12's rule took and the numbers behind it.
8. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Any source file under `specfuse/`.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** If any verdict path was found reading what this feature writes,
stop and escalate.
