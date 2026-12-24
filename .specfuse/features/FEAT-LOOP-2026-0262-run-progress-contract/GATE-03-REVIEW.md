# Gate 3 review — a coordinator hears about a run as it happens

Drafted by `G2-PLAN` on 2026-12-24 under `autonomy_default: review`. Gate 3 is drafted, not
armed: five substantive units (T08–T12) before the terminal `G3-CLOSE`, all `status: draft`.
Gate 2's retrospective answered both load-bearing questions No (no pinned decision changed; no
existing STATUS.json key or event payload field changed name or meaning), so neither escalation
trigger fired and gate 3 builds on gates 1 and 2. It did find one defect in a key gate 2 added:
`halt_at` says `blocked` and `eta` is `null` for the whole of every attempt (Finding 1). Gate 3
fixes it first.

## If you check only three things

1. **T08's fix goes in `stop_rules.next_stop`, and only there.** `next_stop` is the report's
   composer; `loop.py` does not call it, so no driver decision can move. The functions the
   driver does call (`ready_units`, `blocked_stop`, `DISPATCHABLE`) stay as they are, and the
   18 pins must pass unedited (T08 records the SHA-256 before and after). Gate 2 offered a
   second place, the gatherer in `loop.py`; it was not chosen because `plan` copies the same
   rows and would stop showing `in_progress`. One meaning point to accept: `halt_at.units_left`
   will count a unit that is running now (gate 2's retrospective expects that value). Is that
   the count the hub wants?
2. **T11 documents the `hc run` command and does not relaunch the driver.** The main reason: a
   relaunch under `hc run --bg` makes `specfuse run` return at once with `hc`'s exit code, so
   every agent, script or CI step that reads the run's return code changes behaviour. That
   goes against decision 3 (report only). It would also add a third self-start path beside the
   build pin and the run lock, in `loop.py` on the terminal gate, depending on an external
   tool's flags. The rest is in T11. What the operator still has to do in Herdr: checks **H1**
   (does the parent tab roll up the sub-terminal's `blocked`?) and **H2** (what the
   sub-terminal shows after the stop, with and without `--hold`). If H1 fails, the documented
   command is less useful, and a relaunch would not fix that either.
3. **T09's notifications copy `halt_at`; they do not work out the stop again.**
   `SPECFUSE_HALT_*` comes from the run's current `halt_at`. A monkeypatched `next_stop` must
   move it, and an AST scan keeps `stop_rules` imports and status comparisons out of
   `progress_events.py` (`GATE-02-REVIEW.md`'s constraint on gate 3, G2-PLAN criterion 3).
   `stop` reports what actually happened in `SPECFUSE_STOP_REASON`, which covers the stops
   `halt_at` cannot predict (gate 2's open question 4).

## Needs your acknowledgment

- **The policy key is `escalation.event_command`, not `progress.event_command`.** The PLAN
  sketch wrote `progress.event_command`. A top-level `progress:` key is rejected today by
  `validate_agent_policy` ("unknown top-level key"), and
  `tests/test_agent_policy_key_ownership.py` fails when a top-level key has no owning skill.
  That spelling would mean rewriting the `derive-agent-policy` skill (in `plugins/`, then
  synced) to propose and own a fourth block. `escalation` already holds `notify_command`,
  which works the same way, and the skill already owns it. The cost: the name sits under
  "escalation" although most events are routine. If you want `progress.event_command`, say
  so before arming: T09 then adds the top-level key, the ownership test edit and the skill
  text, and its estimate rises by about $1.50.
- **The feature's `planned_cost_usd` (50.00) is below its plan.** The planned units now sum
  to 67.00 (gate 1 20.00, gate 2 25.00, gate 3 22.00). Recorded spend is about $17.60 before
  this unit (gates 1 and 2 including G2-CLOSE-INTERMEDIATE's $4.99), so the money is not at
  risk, but the arm predicate compares against the plan. Raise it to about 70.00, or accept
  the predicate's verdict.
- **T12 may stop on purpose.** If its measurement shows this feature adds 0.3 s or more to a
  batch's bookkeeping, it blocks with the numbers instead of loosening
  `TestObservable.test_clause`. A fix to the outlook refresh in `loop.py` would then be your
  call (a judge module, on the terminal gate).
- **The terminal judge-editing stop will fire before `G3-CLOSE`.** T08 edits `stop_rules.py`;
  T09 edits `loop.py` and `agent_policy.py`. Acknowledge it in `G3-CLOSE`'s
  `judge_edit_acknowledged` with your reason.

## Gate 3 shape

| unit | does | depends on | plan (USD) |
| --- | --- | --- | --- |
| T08 | `halt_at`/`eta` right during an attempt, in `next_stop`; creates the oracle module | — | 4.00 (opus) |
| T09 | `escalation.event_command`: six events, `SPECFUSE_*` env from `halt_at`, never fails or slows | T08 | 5.00 (opus) |
| T10 | `--watch --json`: `{status, stale, age_seconds}` per change | T09 | 3.00 |
| T11 | Herdr without a TTY: documented `hc run` command, one stderr hint; H1/H2 named | T10 | 2.50 |
| T12 | measures gate 2 Finding 5 and decides by rule; doc reverse direction for gate 1's keys | T11 | 2.50 |
| G3-CLOSE | terminal close: retro, H1/H2 outcome, live `halt_at`/`eta`, backtest re-run | T08–T12 | 5.00 |

Total 22.00; `cost_budget_usd` 27.00 (plus one re-attempt of T09, per `planning-discipline.md`
§5). The chain is linear: T09 needs T08's `halt_at`, and every unit edits the oracle module
`tests/test_progress_push_contract.py` (T09 and T10 also share `progress.py` and `loop.py`),
so none could share a batch anyway.

## How gate 2's findings shaped this draft

- **Finding 1 (`halt_at` during an attempt)**: T08, first, with an oracle that samples STATUS.json
  inside the stub session and must fail on today's tree.
- **Finding 2 (notifications read the fixed `halt_at`)**: T09 depends on T08; its AC2 compares
  the environment with STATUS.json at the same moment.
- **Finding 3 (registries)**: T09 adds `progress_events.py` and lists
  `tests/test_judge_path_registry.py` and `tests/test_caller_check_ratchet.py` in `runs_tests:`;
  T10 lists the ratchet for its new flag path.
- **Finding 4 (oracle module from the first unit)**: T08 creates
  `tests/test_progress_push_contract.py` with the other three classes skipped by owner.
- **Finding 5 (`test_clause` flaky)**: T12, last, so it measures everything gate 3 adds.

## Open questions carried forward

From gate 2: whether `wall_seconds` should feed the ETA (still too few points; `G3-CLOSE`
re-runs the backtest, then the PLAN post-merge checklist); "this run's stop" versus "the next
person's turn" across gates (the hub's call; gate 3 adds no field); `eta` accuracy on a real run
(`G3-CLOSE` reads its own live file). Answered or owned in gate 3: unforeseeable stops (T09's
`stop`), the doc's reverse direction for `batch_sessions` and `stop_reason` (T12),
`test_clause` (T12). New: H1, H2, and the policy key's spelling. The full list is in
`GATE-03.md`.

## Runtime probe

n/a: nothing flips a default or a severity. `event_command` is off until configured, `--json` is
a new flag, and the Herdr hint appears only where Herdr shows nothing today.
