---
id: FEAT-LOOP-2026-0262/T07
type: implementation
status: done
attempts: 2
planned_cost_usd: 3.50
produces:
  - specfuse/loop/eta.py
  - specfuse/loop/progress.py
  - scripts/eta_backtest.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_eta.py
  - tests/test_status_plan_contract.py
  - tests/test_parallel_dispatch_oracle.py
  - tests/test_run_progress.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T21:43:35.032317+00:00
duration_seconds: 872.825
cost_usd: 0.934346
input_tokens: 74
output_tokens: 27294
---

# T07 — `eta` in STATUS.json: the hub's estimator, re-measured on this repo

**Objective.** Turn `GATE-02.md` clause 4 green: STATUS.json carries an `eta` to `halt_at`,
from the hub's estimator, with a range re-measured on this repo's own events by a backtest that
stays in the repo; `--watch` shows it.

**Context.** `FEAT-LOOP-2026-0262/T07`; `PLAN.md` Notes, "Gate 2 sketch"; `GATE-02.md`
clause 4. `eta.py`, `scripts/eta_backtest.py` and `tests/test_eta.py` are new; every other
`produces:` path exists and is edited. The hub's estimator is `describe()` / `unit_time()` / `gaps()` in its Herdr
`loop-progress.py` (the handoff's item 4); the rules to port:

- Samples: intervals between consecutive `task_completed` timestamps in this feature's
  `events.jsonl`; intervals of 3 h or more are pauses and are dropped. Under four own samples,
  add the most recent 40 intervals from the repo's eight most recently active other features
  (`basis: repo`, else `basis: feature`).
- `mid = max(units_left × mean(samples) − since, 0.2 × mean(samples))`, where `since` is the
  time from the later of run start and the feature's last completion to now, while the run is
  live. `lo = mid × ETA_LOW`, `hi = mid × ETA_HIGH`.
- `eta` is `null` when fewer than three samples exist, when `halt_at.units_left` is 0, or when
  `halt_at.kind` is `arm`, `human`, `budget` or `blocked`.

Build:

- `specfuse/loop/eta.py`: the estimator as pure functions over event lists and paths. It reads
  `halt_at.units_left` and `halt_at.gate` as inputs; it decides no stop.
- STATUS.json `eta`: `{mid_seconds, lo_seconds, hi_seconds, to, basis, samples}` or `null`.
  `to` is `"done"` when `halt_at.kind` is `done` or the halt is the last gate's end, else
  `"gate <halt_at.gate>"`. Recomputed with `halt_at` (T06's points), and `mid_seconds`
  re-derived from `since` on each beat.
- `scripts/eta_backtest.py`: replays every `.specfuse/features/*/events.jsonl`. At each
  `task_completed` with at least three earlier samples (own or repo history **as of that
  moment**; no look-ahead), the estimate for the rest of that uninterrupted stretch (until the
  next pause or the feature's last completion) is `remaining completions × mean`; the actual is
  the stretch's last completion minus now. It prints the point count, the median of
  actual / estimate, its 25th and 75th percentiles, and the share of actuals inside the
  current `[ETA_LOW, ETA_HIGH]` range. A second section does the same with `wall_seconds`
  (gate 1, on `task_completed`) as the per-unit basis where present, and prints
  `insufficient (n=<k>)` below 30 points.
- `ETA_LOW` / `ETA_HIGH`: set to this repo's measured 25th and 75th percentiles, rounded to two
  decimals; the module docstring records the hub's ×0.66 / ×1.44 beside them and the date and
  point count of the measurement.
- `progress.watch`: the status line gains the ETA when `eta` is not `null` (e.g.
  `~42m (28m–60m) to gate 2`). Run every test module that matches `watch` output
  (LEARNINGS `[FEAT-LOOP-2026-0251/T04]`); `tests/test_run_progress.py` is the known one.
- `tests/test_parallel_dispatch_oracle.py` `TestObservable` also removes `eta` before its
  byte compare (same rule as T06). Remove `TestEta`'s skip in the oracle module.

**Acceptance criteria.**

1. `tests.test_status_plan_contract.TestEta` passes, skip removed: on T06's three-gate fixture
   seeded with at least four earlier `task_completed` events, `eta.to` is `"gate 2"`,
   `eta.basis` is `feature`, `lo_seconds ≤ mid_seconds ≤ hi_seconds`; on the `arm`, `human`,
   `blocked` fixtures and with two samples, `eta` is `null`.
2. `tests/test_eta.py` covers: pause gaps dropped; the four-sample fallback to repo history
   (`basis: repo`); the `0.2 × mean` floor; `since` subtracted only while live; and the
   backtest's replay on a synthetic two-feature event set with a known answer, including the
   no-look-ahead rule (a positive control: a replay that peeks ahead gives a different number).
3. `python3 scripts/eta_backtest.py` exits 0 on this repo and prints both sections. **The
   result block's `notes` reports its output: point count, median actual/estimate, the
   re-measured 25th/75th percentiles, the coverage of the adopted range, and the
   `wall_seconds` section's count or verdict.** G2-CLOSE-INTERMEDIATE copies these into the
   retrospective.
4. `docs/status-file.md` documents `eta` (keys, `to`'s values, when it is `null`, that it is
   an estimate with a stated middle-half range) and the packaged copy matches;
   `TestDocumentedKeys` asserts `eta` is written in its collecting run.
5. `python3 -m unittest tests.test_eta tests.test_status_plan_contract tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b`
   passes.

**Do not touch.** `specfuse/loop/stop_rules.py`. `tests/test_halt_decisions_pinned.py`.
`halt_at` and `plan` (T06). Event payloads: the estimator reads events, it adds no field.

**Verification.** The narrow tier for `implementation`, plus AC5's command.

**Escalation triggers.** If the backtest's median actual/estimate on this repo falls outside
0.8–1.25 (the mean-interval estimator is biased here, unlike the hub's 1.01), do not ship
the range: report a fenced `result` block (`status: blocked`) with the backtest output. If
`wall_seconds` has 30 points or more and its section's median is closer to 1.0 than the
interval basis's, block the same way with both sections: which basis feeds the ETA is the
operator's choice (`GATE-02.md`, open question 1), not this unit's.
