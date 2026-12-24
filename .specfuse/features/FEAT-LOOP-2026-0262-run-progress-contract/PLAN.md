---
feature_id: FEAT-LOOP-2026-0262
title: A run's progress is a documented contract coordinators can read
slug: run-progress-contract
branch: feat/FEAT-LOOP-2026-0262-run-progress-contract
roadmap_goal: A coordinator (Herdr, the orchestrator, a CI dashboard, a chat bot) can tell from documented, versioned files whether a loop run is alive, what it has left, where it will next need a person, and roughly when, and hears about retries, gates and blocks as they happen, without re-implementing any of the driver's rules.
autonomy_default: review
status: active
planned_cost_usd: 70.00
github_issue: 3836
---

# Plan: A run's progress is a documented contract coordinators can read

Coordinators now read a live loop run without anyone asking for it. The hub's Herdr service
line shows a repo's ETA and units done, its gate board shows the unit and check the driver is
on, and it notifies when a run stops, goes silent, retries a unit or slips. It reads only what
the loop already writes: `<feature>/work/STATUS.json` (`progress.py`, FEAT-LOOP-2026-0252),
`events.jsonl`, and the PLAN/GATE/WU front matter. Building that reader showed what any
coordinator has to guess today:

- **Alive or dead.** The heartbeat runs only while a unit's attempt runs (`start_heartbeat`
  at `loop.py` ~14999). During a broad run, a gate close, a judge or a batch wait the file goes
  quiet, and with no `pid` or `host` in it a reader cannot tell a long broad run from a killed
  driver.
- **What is left, and where it stops.** STATUS.json names only the current unit. A reader
  re-parses the plan graph and the WU front matter and repeats the driver's own rules for
  where the run stops next (awaiting review, draft units in the next gate,
  `autonomy_default`, a blocked unit).
- **How long.** No event carries a unit's wall time or a broad run's duration, so the ETA is
  inferred from `task_completed` timestamps. The hub's backtest over about 9,000 points: the
  mean interval between completions × units left is unbiased (median actual/estimate 1.01),
  the median interval underestimates by 1.4×, and a ×0.66–×1.44 range holds the actual
  outcome half the time.
- **What happened between start and stop.** `escalation.notify_command` and the webhook fire
  only at the stop.
- **Herdr state when an agent runs the driver.** `herdr.py` writes to `/dev/tty`; an agent
  running `specfuse run` from its shell tool has none, so that tab never shows blocked or done.

Source: the hub's handoff "Make a run's progress a contract that coordinators can read"
(2026-12-19), items 1–8. Item 9 (a unit that waits on a time or a check) is
FEAT-LOOP-2026-0263: it adds a unit status that verdicts must read, which this feature's
report-only rule forbids. The handoff's test leak is #3784.

## Decisions (2026-12-19)

The operator chose 1–4 from presented options and said "go with your recommendations" for the
rest; 5–8 are those recommendations, applied.

1. **Three gates, one per group.** Gate 1 is the contract and liveness (handoff items 1, 2,
   5); gate 2 the plan, the stop point and the ETA (items 3, 4); gate 3 the push surfaces
   (items 6, 8, 7). Each gate is useful on its own: after gate 1 a reader can tell a dead
   driver from a long broad run. The contract is isolated in gate 1 before any consumer
   commits to its shape (LEARNINGS `[FEAT-LOOP-2026-0016/G3-CLOSE]`). The substantive count
   (about ten across the three gates) is under the ceremony-proportionality threshold
   (`docs/methodology.md` §6), and the split is kept on purpose: the hub's reader moves to
   gate 1's contract before gate 2 builds on it, and gate 2's extraction from verdict code
   deserves its own review boundary.
2. **`halt_at` comes from the driver's own decision code.** Gate 2 first pins today's stop
   and arm decisions with characterization tests, then extracts those checks into functions
   that both the driver and the status writer call. If any pinned decision changes, the unit
   stops instead of adjusting the test. A second copy of the rules in the report is not
   acceptable: that is the drift the hub's reader has today.
3. **Report only.** No gate, arm, close or merge verdict reads anything this feature writes,
   and `progress.py`'s rule stands. Existing STATUS.json fields and event payloads keep their
   meaning; only fields are added.
4. **Herdr without a TTY goes through `hc run`** *(hub answer, 2026-12-19).* `hc label`
   cannot carry a state: labels only place a terminal, and state comes only from OSC 7501
   written to a program's own terminal. The hub probed the alternative from an agent shell
   with no TTY and `HC_TERMINAL_ID` set: `hc run --bg --rm --name <n> -- <program>` gave the
   program its own terminal under the calling one, Herdr took its blocked state and notified
   the parent. So when `HC_TERMINAL_ID` is set and there is no TTY, the driver relaunches
   itself via `hc run --bg --name <feature> [--outlive-parent] -- specfuse run ...`, or
   gate 3 documents that command instead; either way `herdr.py`'s existing TTY path does the
   rest. Gate 3's `plan-next` picks between relaunch and documentation. Unverified: whether
   the parent tab's dot rolls up a sub-terminal's blocked state.
5. **`run_id` is a new, opaque STATUS.json field** *(recommendation applied).* No run-level
   correlation exists today: events carry the feature or unit ID, and
   `.specfuse/rules/correlation-ids.md` defines features and tasks only, so the earlier
   recommendation ("reuse the run's existing correlation") had nothing to reuse. `run_id` is opaque; currently `<feature_id>@<run start, UTC, with microseconds>-<pid>` (amended
   at the gate 2 review, 2026-12-24: seconds alone repeat when two runs start in one second), fixed for the
   whole run, documented as opaque, and not added to events in this feature (an event field
   on every line is a shared-contract change for the hubs).
6. **New states go in an `activity` field, not new `phase` values** *(recommendation
   applied).* Readers switch on `phase` (`agent | gate | between | stopped`) today. The
   run-wide heartbeat adds `activity` (`attempt | broad_run | judge | close | batch_wait |
   between`) beside it, so no existing reader sees an unknown phase.
7. **Autonomy `review`** *(recommendation applied).* The feature edits `loop.py` and gate 2
   extracts code that verdicts run, so the terminal judge-editing stop would fire anyway, and
   a human look at each gate boundary is worth more here than speed. A fresh judge still
   writes the terminal verdict from evidence only.
8. **`docs/status-file.md` is packaged** *(recommendation applied).* Coordinators of target
   projects read the same file, so the doc is listed in `scripts/sync-scaffold-docs.txt` and
   copied to `specfuse/loop/data/docs/`.

**Out of scope:** the waiting state (FEAT-LOOP-2026-0263); `run_id` on events; changing what
any existing STATUS.json field or event payload means; `herdr.py`'s TTY path, which works for
a driver in its own pane; the hub's reader switching to the new fields (a hub follow-up).

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -n "^def \|^PHASE_\|heartbeat" specfuse/loop/progress.py`;
  `grep -n "start_heartbeat\|_progress\.\w*(" specfuse/loop/loop.py`;
  `grep -n "run_id\|RUN-" specfuse/loop/loop.py .specfuse/rules/correlation-ids.md`;
  `ls specfuse/loop/data/schemas/events`; `grep -n "\"task_completed\"\|\"broad_run_result\"\|\"judged\"" specfuse/loop/*.py`.
- **Verdict:** extend `progress.py`. It already owns `write_status`, the heartbeat thread
  (`start_heartbeat` / `stop_heartbeat`), the phase hooks, `notify_stop` and `watch`; every
  item here is a field, a call site or a reader on those. No run-level ID exists to reuse
  (decision 5). Driver events have no per-type payload schema (only the `event_types` list in
  `driver-event.schema.json`), so a duration field is additive. `task_completed`,
  `broad_run_result` and `judged` are each built at one site in `loop.py`. Gate 2's halt
  rules live in `loop.py`/`arm_eval.py`/`gate_eval.py` and are extracted, not re-written
  (decision 2).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no check changes severity.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0262/T01
        file: WU-01-status-contract-and-identity.md
        depends_on: []
      - id: FEAT-LOOP-2026-0262/T02
        file: WU-02-run-wide-heartbeat.md
        depends_on: [FEAT-LOOP-2026-0262/T01]
      - id: FEAT-LOOP-2026-0262/T03
        file: WU-03-event-durations.md
        depends_on: [FEAT-LOOP-2026-0262/T01]
      # --- closing sequence: non-terminal gate ---
      - id: FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE
        file: WU-90-gate-1-close-intermediate.md
        depends_on: [FEAT-LOOP-2026-0262/T01, FEAT-LOOP-2026-0262/T02, FEAT-LOOP-2026-0262/T03]
      - id: FEAT-LOOP-2026-0262/G1-PLAN
        file: WU-91-gate-1-plan-next.md
        depends_on: [FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE]
  - gate: 2
    file: GATE-02.md
    work_units:
      - id: FEAT-LOOP-2026-0262/T04
        file: WU-04-pin-stop-and-arm-decisions.md
        depends_on: []
      - id: FEAT-LOOP-2026-0262/T05
        file: WU-05-extract-stop-rules.md
        depends_on: [FEAT-LOOP-2026-0262/T04]
      - id: FEAT-LOOP-2026-0262/T06
        file: WU-06-plan-and-halt-at.md
        depends_on: [FEAT-LOOP-2026-0262/T05]
      - id: FEAT-LOOP-2026-0262/T07
        file: WU-07-eta-and-backtest.md
        depends_on: [FEAT-LOOP-2026-0262/T06]
      # --- closing sequence: non-terminal gate ---
      - id: FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE
        file: WU-90-gate-2-close-intermediate.md
        depends_on: [FEAT-LOOP-2026-0262/T04, FEAT-LOOP-2026-0262/T05, FEAT-LOOP-2026-0262/T06, FEAT-LOOP-2026-0262/T07]
      - id: FEAT-LOOP-2026-0262/G2-PLAN
        file: WU-91-gate-2-plan-next.md
        depends_on: [FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE]
  - gate: 3
    file: GATE-03.md
    work_units:
      - id: FEAT-LOOP-2026-0262/T08
        file: WU-08-halt-at-during-an-attempt.md
        depends_on: []
      - id: FEAT-LOOP-2026-0262/T09
        file: WU-09-event-command.md
        depends_on: [FEAT-LOOP-2026-0262/T08]
      - id: FEAT-LOOP-2026-0262/T10
        file: WU-10-watch-json.md
        depends_on: [FEAT-LOOP-2026-0262/T09]
      - id: FEAT-LOOP-2026-0262/T11
        file: WU-11-herdr-without-a-tty.md
        depends_on: [FEAT-LOOP-2026-0262/T10]
      - id: FEAT-LOOP-2026-0262/T12
        file: WU-12-batch-bookkeeping-and-doc-keys.md
        depends_on: [FEAT-LOOP-2026-0262/T11]
      # --- closing sequence: terminal gate ---
      - id: FEAT-LOOP-2026-0262/G3-CLOSE
        file: WU-90-gate-3-close.md
        depends_on: [FEAT-LOOP-2026-0262/T08, FEAT-LOOP-2026-0262/T09, FEAT-LOOP-2026-0262/T10, FEAT-LOOP-2026-0262/T11, FEAT-LOOP-2026-0262/T12]
```

## Post-merge checklist

- After gate 1 merges, tell the hub that the contract (`schema_version`, identity fields,
  run-wide heartbeat, event durations) has landed, so its Herdr reader can switch its liveness
  check to `updated_at` + `heartbeat_seconds` + `pid`.
- After gate 2 merges, tell the hub that `plan`, `halt_at` and `eta` have landed, so its
  reader can drop its own copy of the stop rules and its own estimator for new loops.
- Run a real feature with a broad run of several minutes and confirm STATUS.json's
  `updated_at` keeps moving while `activity` is `broad_run`.
- After gate 3 merges, tell the hub that `escalation.event_command`, `--watch --json` and the
  documented `hc run` command have landed, and that `halt_at.units_left` counts a unit running
  now; send it the outcome of checks H1 and H2 (`GATE-03.md`), or ask it to run them.
- Re-run `python3 scripts/eta_backtest.py` once the `wall_seconds` section has 30 or more
  points, and decide whether `wall_seconds` should feed the ETA (gate 2 open question 1).

## Notes

- **Gate 2 sketch** (drafted by `G1-PLAN`). Characterization tests that pin today's stop and
  arm decisions on fixtures (gate awaiting review, draft units in the next gate,
  `autonomy_default` of each kind, a blocked unit, all done); then the extraction of those
  checks into shared functions the driver calls; then `plan` and `halt_at` in STATUS.json
  from those functions; then the ETA (`eta: {mid_seconds, lo_seconds, hi_seconds, to, basis,
  samples}`) ported from the hub's estimator (mean interval between `task_completed` in the
  feature, falling back to the repo's recent features under four samples, gaps over 3 h
  treated as pauses), its range re-measured on this repo's own events by a backtest script
  kept in the repo, and shown by `--watch`. Its `feature_oracle` needs to prove: on a
  three-gate fixture with gate 2 armed and gate 3 draft, `plan`, `halt_at` and `eta.to`
  match what the driver then does (it stops for review after gate 2 and arms nothing).
  **Uncertain:** whether `wall_seconds` from gate 1 should feed the ETA instead of completion
  intervals. The backtest decides; the hub's numbers say intervals are already unbiased.
- **Gate 3 sketch** (drafted by gate 2's `plan-next`). `progress.event_command` in
  `agent-policy.yml` (unit started, unit completed, retry, gate reached, unit blocked, stop;
  argument list, `SPECFUSE_*` environment, timeout, never fails or slows a run, bursts
  coalesced); `specfuse-loop --watch --json`, one JSON line per status change; Herdr state
  without a TTY through `hc run` (decision 4). **Uncertain:** relaunch versus documented
  command, and whether the parent tab rolls up a sub-terminal's blocked state.
  *Drafted by `G2-PLAN` (2026-12-24)* as T08–T12: T08 fixes `halt_at`/`eta` during an attempt
  (gate 2 Finding 1) inside `stop_rules.next_stop` only; T09 is `escalation.event_command`
  (not `progress.event_command`: a new top-level policy key needs a skill owner, see
  `GATE-03-REVIEW.md`); T10 `--watch --json`; T11 documents the `hc run` command and does not
  relaunch (reasons in T11), with checks H1 (roll-up) and H2 (after exit) left to the
  operator; T12 measures gate 2 Finding 5 and closes open question 5.
- LEARNINGS `[FEAT-LOOP-2026-0250/T04]`: a unit that edits `docs/*.md` refreshes its packaged
  copy under `specfuse/loop/data/docs/` in the same unit (`scripts/sync-scaffold.sh`).
- LEARNINGS `[FEAT-LOOP-2026-0251/T04]`: a unit that adds driver output runs every test module
  that matches driver output text, not only its own.
- `produces:` lists only `.py` files under `tests/` (#3539).
- Herdr's stopgap front matter (`waiting:`, `wait_until:`) was checked on 2026-12-19:
  `lint_plan` output is unchanged by those keys and the driver keeps them when it rewrites
  `status`/`attempts`. Nothing here may change that.
