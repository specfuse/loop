---
gate: 2
status: passed
feature_oracle: "python3 -m unittest tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract -v -b"
cost_budget_usd: 31.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:302fb43ddb77e9429f607f292c034779c66d298a:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:6b997cd72fde79fcac53bf3bb3deb90daab1b378:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:987ec7c8411e8ad80b3285f92661b2d4097155b6:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff:fc008f5df2573d2297999c3bac326e1e5e460725
  ran_at: 2026-12-24T23:02:33.713179+00:00
  ok: true
  failing: []
---

# Gate 2 — STATUS.json carries the plan, the next stop point and an ETA

Drafted by `FEAT-LOOP-2026-0262/G1-PLAN` from `PLAN.md` Notes, "Gate 2 sketch", and gate 1's
retrospective (which found no existing key or field changed meaning, so gate 2 builds on
gate 1's contract).

## Definition of done

**Stated as an outcome.** In temporary feature folders, with a stubbed agent session and stub
gate commands, driven through `loop.run()`:

1. **Today's decisions are pinned.** `tests/test_halt_decisions_pinned.py` (T04) records,
   through `loop.run()`, every stop and arm decision listed in T04 (P1–P8: gate selection,
   drafts in the entered gate, a `human` unit, the budget brake, a `blocked_human` unit, gate
   end under each `autonomy_default` including `auto` with a clean and a dirty predicate, the
   terminal gate and a re-run on a gate awaiting review). It passed on the tree before T05 and
   is byte-identical at the close.
2. **One copy of the rules.** Each pinned decision is made by a function in
   `specfuse/loop/stop_rules.py`, which the driver calls at the site where it decided before
   (T05). `stop_rules.py` imports nothing from `progress` and reads no `STATUS.json`
   (`TestReportOnly` scans it).
3. **`plan` and `halt_at`.** STATUS.json carries `plan` and `halt_at` (T06), documented in
   `docs/status-file.md` and its packaged copy, and `halt_at` is the value of
   `stop_rules.next_stop`: a test that changes a `stop_rules` function sees `halt_at` follow.
   `halt_at` is the stop the run reaches if every remaining unit passes; the doc names the
   stops it does not predict. **The oracle scenario:** on a three-gate fixture with gate 1
   passed, gate 2 armed and gate 3 draft under `autonomy_default: review`, the first status
   write of the run says `halt_at` = gate 2, `gate_end`, `arms_next: false`,
   `needs_person: true`, and `eta.to` = `"gate 2"`; the driver then dispatches exactly
   `units_left` units, sets gate 2 to `awaiting_review`, leaves every gate 3 unit `draft` and
   writes no `gate_auto_armed`. The positive control: under `auto` with a clean predicate,
   `halt_at` says `arms_next: true` and the driver arms gate 3.
4. **`eta`.** STATUS.json carries `eta` (`mid_seconds`, `lo_seconds`, `hi_seconds`, `to`,
   `basis`, `samples`), or `null` where `halt_at` leaves nothing to estimate, computed by the
   hub's estimator ported into `specfuse/loop/eta.py` (T07). Its range comes from
   `scripts/eta_backtest.py` run on this repo's events, and the close reports that
   measurement. `specfuse-loop --watch` shows the ETA.
5. **Report only, nothing else changes.** No gate, arm, close or merge verdict reads `plan`,
   `halt_at` or `eta`. Every existing STATUS.json key and event payload field keeps its name and
   meaning. Every existing test passes unchanged apart from edits forced by the new keys in a
   byte-compared file (`tests/test_parallel_dispatch_oracle.py` `TestObservable`), each named
   in the close.

The `feature_oracle` proves 1–5 (it re-runs gate 1's `tests.test_status_contract`, which holds
`TestReportOnly` and `TestDocumentedKeys`). It is red on the current tree: neither gate 2
module exists. T04 creates the pinned module (green on arrival, by design); T06 creates
`tests/test_status_plan_contract.py` with `TestPlanAndHaltAt` green and `TestEta` skipped
naming T07; T07 removes the skip. A skip surviving to the close is a hollow oracle.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Pin before extracting.** T05 does not start until T04's tests pass on today's tree. A T04
  test that fails after T05 is a changed decision: T05 blocks, it does not edit the test.
- **One copy.** `halt_at` comes from `stop_rules`, never from rules restated in
  `progress.py`. A unit that finds it needs a decision `stop_rules` lacks blocks.
- **Name the fixture.** Every clause that says "through `loop.run()`" uses a named fixture
  that reaches the decision (gate 1's lesson); T04 lists one per pin.
- **Positive controls.** P7 clean vs dirty predicate; `halt_at` under `review` vs `auto`; a
  monkeypatched `stop_rules` function moving `halt_at`; the backtest's no-look-ahead control.
- **Name the tests that pin the old shape.** T06 and T07 add keys to a byte-compared file and
  list `tests/test_parallel_dispatch_oracle.py` in `produces:`; T07 changes `--watch` output
  and lists `tests/test_run_progress.py`.
- **Blocks are fenced `result` blocks.** Every escalation trigger in this gate says so.
- **No reading chosen silently; report only.** Carried forward from gate 1.
- **Expected self-halt.** T05 and T06 edit `loop.py`, a judge surface; acknowledge the stop
  with your own reason and `/unblock-wu`.

## Runtime probe

n/a: no default value or severity flips. T05 changes where code lives, not what it decides;
T04's pins are its probe.

## Open questions carried forward

1. **Should `wall_seconds` feed the ETA?** (`PLAN.md` Notes.) Gate 1 added it, but only units
   completed on a build that has T03 carry it, so the backtest will likely report
   `insufficient`. It also leaves out the broad runs and gate overhead between units, which
   intervals include. T07 measures and blocks only if `wall_seconds` already beats intervals
   on 30 points or more; otherwise the close records the count and the question goes to the
   post-merge checklist.
2. **"This run's stop" or "the next person's turn"?** One `specfuse run` process runs one gate
   and returns, even after an auto-arm. `halt_at` reports this run's stop plus `arms_next` and
   `needs_person`; the hub's reader counted through auto gates. Whether a coordinator also
   wants the next human stop across gates is for the hub to say after it reads gate 2.
3. **`arms_next` before the next gate is drafted** is `null` under `auto`: the predicate runs on
   what plan-next writes at gate end. Accepted as unknown, not guessed.
4. **Unforeseeable stops** (an attempt escalating, a broad-run failure, the driver-restart
   halt, the terminal judge-editing stop) are not in `halt_at`. Gate 3's stop notification
   reports them when they happen.
5. **The doc's reverse direction for gate 1's keys** (`batch_sessions`, a non-null
   `stop_reason`): gate 2 asserts it only for `plan`, `halt_at` and `eta`. Still unowned.
6. **`run_id`'s format** (gate 1 Finding 1): needs the operator's acknowledgment at this
   review; see `GATE-02-REVIEW.md`.
7. **The broad `tests` gate's ceiling** (gate 1 Finding 2): 1730 s of 1800 s, and gate 2 adds
   run-driving tests.

## Reflection notes

Armed 2026-12-24 as drafted. Open question 2: `halt_at` reports this run's stop with
`arms_next` and `needs_person`, as drafted; the cross-gate "next person's turn" waits for the
hub's reading of gate 2. Open questions 6 and 7 answered (decision 5 amended; `tests` timeout
2700 s). `planned_cost_usd` raised to 50.00.

Gate 2 reviewed 2026-12-24. The first broad run failed twice on registries, not behaviour: the
caller-check ratchet matches `name(`, so `functools.partial(progress_outlook_inputs, ...)` read
as test-only (now a direct call), and `stop_rules.py` / `eta.py` were unclassified
(`stop_rules.py` decides the arm `loop.run()` performs, so it is a judge module; `eta.py`
decides nothing). Fixed in 1f69c3a7; the re-run was clean.
