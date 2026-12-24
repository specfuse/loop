# Gate 2 review — STATUS.json carries the plan, the next stop point and an ETA

Drafted by `G1-PLAN` on 2026-12-24 under `autonomy_default: review`. Gate 2 is drafted, not
armed: four substantive units (T04–T07) plus its close and plan-next, all `status: draft`.
Gate 1's retrospective answered its load-bearing question cleanly (no existing STATUS.json key
or event payload field changed name or meaning), so the escalation trigger did not fire and
gate 2 builds on gate 1's fields.

## If you check only three things

1. **T04's pin list is the definition of `halt_at`.** Check the P1–P8 table in
   `WU-04-pin-stop-and-arm-decisions.md` against how you expect the driver to stop. Reading
   `loop.py` for this draft found that one `specfuse run` process runs **one gate** and
   returns, also after an auto-arm (`main()` calls `run()` once). So `halt_at` reports this
   run's stop, with `arms_next` and `needs_person`, not the next human stop across auto gates
   as the hub's reader computes it (open question 2). T05's escalation trigger is "a pinned
   decision changed", and `tests/test_halt_decisions_pinned.py` is in T05's and T06's
   Do-not-touch.
2. **`halt_at` predicts only planned stops.** It is the stop reached if every remaining unit
   passes. Attempt escalations, broad-run failures, the driver-restart halt and the terminal
   judge-editing stop are not predicted (open question 4); the vocabulary is `arm | human |
   budget | blocked | gate_end | done` (T06). Is that the contract the hub wants?
3. **T07 replaces the hub's ×0.66/×1.44 with this repo's measured quartiles,** and blocks
   instead of shipping if the median actual/estimate on this repo is outside 0.8–1.25, or if
   `wall_seconds` already beats intervals on 30+ points (open question 1). The close reports
   the measurement.

## Needs your acknowledgment

- **`run_id`'s format (gate 1 Finding 1).** The code writes
  `<feature_id>@<YYYYMMDDTHHMMSS><microseconds>Z-<pid>`; PLAN decision 5 says
  `YYYYMMDDTHHMMSSZ`. Seconds alone repeat when the oracle starts two runs in one second. The
  recommendation is to amend decision 5's text to "opaque; currently
  `<feature_id>@<UTC start with microseconds>-<pid>`" and keep the code. This draft did not
  edit the decision; that is yours to approve.
- **The broad `tests` gate is near its ceiling (gate 1 Finding 2).** 1800 s (timeout, under
  load), 1008.6 s and 1729.5 s in gate 1, against an 1800 s ceiling. T04, T06 and T07 add
  run-driving tests (T04 must report its module's runtime, budget 60 s). Before gate 2's
  broad run, either re-measure on a quiet machine or raise the `tests` timeout in
  `.specfuse/verification.yml`; this draft changes neither.
- **The feature's `planned_cost_usd` (25.00) is now below its plan.** Gate 1's units planned
  20.00 and gate 2's plan 25.00. Gate 1 actually spent about $4.28 (units $1.42, close $2.86),
  so the money is not at risk, but the arm predicate compares against the baseline plan. Raise
  it or accept the predicate's verdict.

## Gate 2 shape

| unit | does | depends on | plan (USD) |
| --- | --- | --- | --- |
| T04 | pins P1–P8 through `loop.run()`, green on today's tree; tests only | — | 3.00 |
| T05 | extracts each pin into `specfuse/loop/stop_rules.py`; driver calls it; pins unedited | T04 | 4.50 (opus) |
| T06 | `plan`, `halt_at` from `stop_rules.next_stop`; doc; the oracle scenario | T05 | 3.50 |
| T07 | `eta` from the ported estimator; `scripts/eta_backtest.py`; `--watch` | T06 | 3.50 |
| G2-CLOSE-INTERMEDIATE | retro incl. "did a pin change" and the backtest numbers | T04–T07 | 4.50 |
| G2-PLAN | drafts gate 3 | close | 6.00 |

Total 25.00; `cost_budget_usd` 31.00 (plus one re-attempt of the largest unit, per
`planning-discipline.md` §5). The chain is linear on purpose: T05 needs T04's pins green
first, T06 needs T05's functions, and T07 needs `halt_at.units_left` and edits the same files
as T06.

## How gate 1's findings shaped this draft

- **Finding 3 / "name the fixture that reaches X".** Every pin and the oracle scenario name a
  fixture: `tests/test_arm_wiring.py`'s `write_armable_feature` (multi-gate, autonomy dial,
  clean or dirty predicate) or T04's own builder.
- **"Name the tests that pin the old shape".** T06 and T07 list
  `tests/test_parallel_dispatch_oracle.py` (STATUS.json byte oracle) in `produces:`; T07 lists
  `tests/test_run_progress.py` for the `--watch` line.
- **"A block is a fenced `result` block".** Every escalation trigger in T04–T07 and both
  closing units says so.
- **"Doc reverse direction" (did-not-verify 3).** T06 and T07 assert their own keys are
  written; gate 1's `batch_sessions` stays unowned (open question 5).

## Runtime probe

n/a: no default or severity flip. T05 moves decisions without changing them, and T04's pins
are the probe that proves it.

## Constraint on gate 3

Gate 3's "gate reached" and "stop" notifications that say where the run stops next read
`halt_at` or call `stop_rules`; G2-PLAN's criterion 3 carries this. Nothing else about gate 3
is fixed here.
