---
feature_id: FEAT-LOOP-2026-0271
title: A unit's recorded cost covers every attempt, and an under-recorded session says so
slug: unit-cost-every-attempt
branch: feat/FEAT-LOOP-2026-0271-unit-cost-every-attempt
roadmap_goal: "`task_completed` carries the unit's total across every attempt, including attempts from a driver process that did not survive, alongside the last attempt's figure. An `attempt_outcome` whose usage could not be read in full says so in an additive field, and the close's cost reconciliation counts and names such attempts instead of trusting their figure."
autonomy_default: auto
status: active
github_issue: 3885
close_profile: light
planned_cost_usd: 18.50
---

# Plan: a unit's recorded cost covers every attempt

A close that reconciles cost from `task_completed` under-reports some retried units (#3885). On a
consumer, a unit's `events.jsonl` holds two `task_started` events, each followed by an
`attempt_outcome` with `attempt: 1` and `re_arm_count: 0`: a failed $0.72, then a passed $1.03. The
driver process ended after the first attempt failed. That attempt's `attempt_outcome` had already
been flushed (`flush_events` then `wu_events.clear()` after every failed attempt, `loop.py` near line
18622), but its cost lived only in the process's `cum_usage`, which starts at zero for every dispatch
(`loop.py:17329`). The next `specfuse run` re-dispatched the unit from attempt 1, and `task_completed`
and the frontmatter recorded $1.03 of the $1.75 spent. Within one process, retries already sum (#3871,
pinned by `tests/test_cost_tracking.py::test_cost_sums_every_attempt_when_the_unit_passes`). Across
re-arms, `fold_cumulative_on_rearm` (#3552) already folds the prior cycle. What is missing is the
attempts of a dead process in the current cycle.

Separately, an `attempt_outcome` recorded 318 output tokens for a session that wrote a full unit, and
nothing marks it. Decision 3 gives the cause found in the code and the corpus: the driver takes token
counts from the session envelope's `usage` block, which is not always a running total, and cost from
`total_cost_usd`, which is. This feature records when a figure could not be read in full, and tells
the close which attempts those are.

## Decisions (2027-01-01)

This folder was drafted in answers-supplied mode. Decisions S1–S3 were supplied by the operator with
the drafting request; they are decided, not assumed. The operator's standing instruction was to proceed
on recommendations, so decisions 1–12 are the drafter's recommendations, recorded here as
**assumptions** for the gate-1 reviewer. Each one has a confidence level (high, medium or low).

- **S1. Who uses this (operator).** The operator reading a close's cost analysis, and the consumers of
  the figures: the dollar cap (FEAT-LOOP-2026-0223) and estimate calibration.
- **S2. Shape (operator).** Autonomy `auto`. One gate with a single terminal `close` (size rule,
  `docs/methodology.md` §6).
- **S3. Out of scope (operator).** Re-pricing historical `events.jsonl`; changing pricing tables; the
  dollar-cap logic itself, beyond consuming the corrected total.

1. **How a dead process's attempts are recovered (assumption, confidence medium-high).**
   - *What counts as unsettled.* An `attempt_outcome` event for the unit whose `timestamp` is later
     than the unit's new frontmatter field `cost_settled_through`. `write_cost_to_wu` stamps that
     field with the current UTC time, in the same write set as `cost_usd`, the token counts and
     `duration_seconds`, and always stamps it, including when it writes no cost (the early return).
     Every outcome that records cost calls it, and that is the outcome the commit makes durable. So
     a committed marker means: every attempt before this instant is in `cost_usd`, or in
     `cumulative_cost_usd` after a re-arm fold. This follows [FEAT-LOOP-2026-0067/G1-CLOSE/state-not-value]:
     "settled" is read from a field whose only job is to record it, stamped with the effect, and
     never inferred from a cost value or from which event type a path happens to emit.
   - *Marker absent* (a unit never settled, or one last settled by a driver from before this
     feature): the unsettled attempts are those after the later of the unit's latest `task_completed`
     and latest `re_arm_dispatched` event, or every `attempt_outcome` for the unit when it has
     neither. That covers the consumer's case, a first dispatch that died, and never counts a cycle a
     re-arm fold already moved into `cumulative_cost_usd`.
   - *Where.* At dispatch start, after the re-arm fold (`loop.py:17233`) and before the attempt loop.
     The unsettled attempts' `cost_usd`, `input_tokens`, `output_tokens` and `duration_seconds` seed
     `cum_usage` in place of zero. A new `cost.py` function reads them; `run()` prints one line naming
     how many were recovered and their cost.
   - *Idempotent by construction.* Seeding writes nothing. Every restart re-derives the same set from
     `events.jsonl` and the committed marker, so any number of restarts before the unit settles
     recover every flushed attempt exactly once. The set shrinks only when an outcome commits a new
     marker.
   - *The invariant the gate asserts.* For an implementation unit that reaches `task_completed`,
     `cumulative_cost_usd` equals the sum of `cost_usd` over every `attempt_outcome` for the unit in
     `events.jsonl`, whatever mix of passes, blocks, re-arms and dead processes came first.
   - *Alternatives not taken.* (a) A committed fold at dispatch start into `cumulative_cost_usd`,
     which is what `fold_cumulative_on_rearm` does. Not taken because the recovered attempts belong to
     the current re-arm cycle (same `re_arm_count`). In `cumulative_cost_usd`, the prior-cycles field,
     `task_completed.cost_usd` would still read $1.03 on the consumer's unit. It would also cost a
     commit before every dispatch. (b) "Unsettled means after the unit's last terminal event".
     Not taken because terminal paths differ: the agent-blocked path may insert a fix unit and re-arm,
     and one escalation uses the feature ID as its correlation ID. Listing them is exactly the
     value inference the lesson above rules out.
   - *Amendment after T02's escalation (2026-12-31).* T02 found two defects in the rule above.
     (i) The `undeclared_driver_edit` refusal commits `write_cost_to_wu` (cost and marker) while the
     unit stays in flight; the marker then covers the refused attempt, the retry seeds nothing and
     starts `cum_usage` at zero, and its own write overwrites `cost_usd`, losing the refused attempt.
     (ii) The `prep_halted`, agent-`blocked` and `passed` sites stamp the marker before the terminal
     `attempt_outcome` exists, so that outcome post-dates the marker and is counted again after a
     re-arm fold. Resolution, keeping `fold_cumulative_on_rearm` and `emit_attempt_outcome` untouched:
     - *Seed from what is settled, then add what is not.* At dispatch start, after the re-arm fold,
       `cum_usage` starts from the unit's committed per-cycle fields (`cost_usd`, `input_tokens`,
       `output_tokens`, `duration_seconds`; zero after a fold, which resets them), plus the unsettled
       attempts. This is what the marker already means: everything before it is in `cost_usd`. A
       committed in-flight write is therefore carried, not overwritten (fixes i).
     - *Unsettled means after the latest of three floors:* the `cost_settled_through` marker, the
       unit's latest `task_completed`, and its latest `re_arm_dispatched`. Every path that ends a
       cycle is followed by one of the two events before the unit is dispatched again, so an outcome
       stamped late by its own write is behind a floor by the time anything recovers (fixes ii). The
       marker-absent rule is this rule with the marker missing. Where a blocked path can emit its
       outcome before its write, T02 reorders it anyway, so the marker alone is right on that path.
     - The invariant, idempotence and the no-commit-at-dispatch property are unchanged.
2. **`task_completed` field meanings (assumption, confidence high).** `cost_usd` keeps its name and
   now means every attempt of the current re-arm cycle, recovered attempts included. Today it means
   this process's attempts of the cycle: in-process retries are already summed, and on the consumer's
   unit $1.03 was the only attempt the second process ran. `cumulative_cost_usd` keeps its formula
   (prior cycles plus `cost_usd`), so it becomes the complete lifetime total. New additive fields:
   `last_attempt_cost_usd` (the final attempt's own cost, also `attempts_usage[-1].cost_usd`),
   `recovered_cost_usd` (0.0 when nothing was recovered) and `recovered_attempts` (a list of
   `{timestamp, attempt, outcome, cost_usd}`, empty when none). `attempts`, `attempts_usage` and
   `attempts_lifetime` keep their meaning (this process's attempts). The recovered count is the length of
   `recovered_attempts`.
   *Consumers checked* (`grep -rn task_completed specfuse/ scripts/`): no code reads
   `task_completed.cost_usd`. `eta.py` and `scripts/eta_backtest.py` read timestamps and
   `wall_seconds`, and `gate_eval.py` reads only the event type. The gate budget brake and `arm_eval`
   sum `attempt_outcome` events through `cost.wu_lifetime_cost_usd`, so they already count
   dead-process attempts. The dollar cap sums the envelopes of the agent's own sessions
   (`specfuse/agent/run.py:1243`, through `invoke.usage_cost_usd`), not `events.jsonl`. The change
   therefore reaches human and close readers only, and moves them towards the real spend.
   *Not taken:* making `cost_usd` the last attempt (it breaks the #3871 test and the meaning closes
   read), or adding a `total_cost_usd` (a third total beside `cost_usd` and `cumulative_cost_usd`).
3. **What the 318-token session was, and the partial marker (assumption, confidence medium).**
   *Finding.* `dispatch()` runs `claude -p --output-format json` (`loop.py:7391-7392`). Then
   `parse_claude_json_output` (`loop.py:7408`) takes cost from the envelope's `total_cost_usd`
   (`loop.py:7425`) and the four token counts from its `usage` block (`loop.py:7428-7432`), and
   nothing cross-checks them. The installed CLI's own field description (in the `claude` binary,
   version 2.1.358) says `total_cost_usd` and `modelUsage` are running totals, and `usage` only
   "where that is a running total; a per-turn main-loop usage keeps its turn-end value". The binary
   also has an internal `usageSinceLastResult`. The corpus agrees. In this repository, 25 of the 891
   `attempt_outcome` events with cost above $0.05 carry token counts that would price below half of
   their `total_cost_usd`. One example is `FEAT-LOOP-2026-0262/T06`: passed, 10 files touched,
   `output_tokens: 69`, `cache_read_input_tokens: 131244`, `cost_usd: 1.058`. Its tokens describe
   one final turn. Its cost describes a whole session. So the usual case is that tokens are
   under-read and cost stands. The consumer's T04 event could not be inspected here, so whether its
   cost was also low is not known.
   *The marker.* The payload gains `usage_partial: true` and `usage_partial_reason`. Both are absent when
   the usage was read in full, as `permission_denials` is. The reasons are all conditions the driver
   can detect from the envelope alone, with no pricing table:
   - `no_envelope`: cost tracking is on and `parse_claude_json_output` returned no usage (not JSON,
     not an object, or neither cost nor usage). Cost is recorded as 0 and the spend is unknown.
     `dispatch()` sets it, because it is the one place that knows cost tracking was asked for.
     `parse_claude_json_output` keeps returning `None` (pinned by `tests/test_cost_tracking.py`).
   - `no_total_cost`: the envelope parsed but had no numeric `total_cost_usd`. Cost is recorded as 0
     and the spend is unknown.
   - `tokens_not_running_total`: the envelope has a `modelUsage` object whose `outputTokens`, summed
     across models, are more than twice `usage.output_tokens`. Token counts are under-read. Cost is
     the session's running total and stands. The factor of 2 leaves room for the small side calls
     `modelUsage` also counts, and matches the corpus's split: 841 of the 891 events price within
     0.8–1.4× of their cost, and 25 price below 0.5×.

   *Options for the third reason.* (i) The ratio test above. It flags the observed failure and needs
   no pricing, but it is a heuristic whose factor was set from one repository's corpus. This is the
   recommendation. (ii) Flag only `no_envelope` and `no_total_cost`, and leave token under-reads
   unmarked. This is certain and small, but it leaves the reported case unmarked. (iii) Rewrite the
   four token fields from the `modelUsage` sums. That fixes the numbers, but it changes every
   token series and the zero-token guard's input (`is_zero_token_attempt` reads `input_tokens`), and
   it rests on a field shape the driver has never read. It is a follow-up at most.
   The judge session's usage and `specfuse/agent/invoke.py`'s parser (the agent's own sessions) are
   out of scope. Both are follow-ups.
4. **How the close counts and names partial attempts (assumption, confidence medium-high).** It uses
   a helper and a prompt section, not a new lint check. `cost.py` gains `unit_cost_rows(events_path,
   wu_ids)`, a dependency-light reader like `wu_lifetime_cost_usd`. For each unit it returns the
   number of attempts, the summed `cost_usd` and the partial attempts (attempt, timestamp, reason).
   `loop.py` gains `format_recorded_cost_section(wu, feature_dir)`. `prepare_unit_dispatch` appends it
   after `format_verification_record_section`, for `close` and `close-intermediate` units:
   `## Recorded cost` lists each substantive unit of the gate with its attempts, cost and
   `planned_cost_usd`, then each partial attempt with what its reason leaves untrusted. It also says
   that `## Cost analysis` must state the count, name each one, and not present an unread figure as
   the spend. `close-discipline.md` says the same in one paragraph.
   *Why no closing-requirement check.* It would have to parse the close's prose, it would be a new
   refusal (a `closing_requirements` guard), and `## Cost analysis` is itself required only off-plan.
   If closes ignore the section, a check is the follow-up.
5. **Frontmatter `cost_usd` gets the recovered attempts too (assumption, confidence high).** Yes:
   `write_cost_to_wu` writes from `cum_usage`, which the recovery seeds, so `cost_usd`, the token
   counts and `duration_seconds` include them. `gate_eval`'s per-unit ratio check for auto-close
   (`gate_eval.py:85`, frontmatter `cost_usd` against `planned_cost_usd`) then sees the real cost,
   which may turn auto-close off for a unit that really overran. That is the correct direction, and
   a default input that changes, not a severity flip. A later re-arm fold moves the figure into
   `cumulative_cost_usd` unchanged.
6. **Judge surfaces (assumption, confidence high).** This feature edits `specfuse/loop/loop.py` and
   `specfuse/loop/cost.py` (both in `arm_eval.JUDGE_MODULES`), `.specfuse/rules/close-discipline.md`
   and its packaged copy, and `specfuse/loop/data/templates/WU.template.md`. `events_stats.py` is not
   a judge module. No new module is added, so `JUDGE_MODULES` and `NON_JUDGE_MODULES` do not change.
   The terminal close is therefore expected to halt for the operator's `judge_edit_acknowledged` on
   `WU-90-gate-1-close.md` and `/unblock-wu`. No unit writes that field.
7. **No event-schema change (assumption, confidence high).** No new event type is added. The new
   fields ride on `task_completed` and `attempt_outcome` payloads, and
   `specfuse/loop/data/schemas/driver-event.schema.json` constrains event types, not payloads (its
   `$comment` says so for `driver_staleness_detected`). A consumer on the previous scaffold lints and
   validates unchanged. A recovery is announced on the console and in `task_completed`, not by a new
   event.
8. **Estimate calibration reads the marker (assumption, confidence medium).** `events_stats.collect`
   leaves attempts marked `no_envelope` or `no_total_cost` out of the passing-cost percentiles and
   the waste sum, and counts them per unit type as `cost_unread`. Those $0 rows would otherwise drag
   the medians that planning floors and `policy_proposals`' dollar-cap proposal are read from.
   `tokens_not_running_total` attempts stay counted, because their cost stands.
9. **Known limits, recorded rather than designed around (assumption, confidence high).** An attempt
   killed before its `attempt_outcome` was flushed leaves no record and cannot be recovered
   ([FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE]). A gate revert that removes events takes their cost
   with it ([FEAT-LOOP-2026-0104/G1]). History is not re-priced (S3). A re-armed unit last settled
   before this feature uses decision 1's marker-absent rule.
10. **Close profile `light` (assumption, confidence high).** The feature is standalone, with one gate
    and five substantive units, so it takes `light` (`close-discipline.md` §1b). An off-plan gate is
    held to `full`.
11. **Order and the oracle (assumption, confidence high).** Every unit from T01 to T04 edits
    `loop.py` or `cost.py`, and T05 documents what they shipped, so the units run in sequence. T01
    creates `tests/test_unit_cost_oracle.py` with its own case live and one skipped class for each of
    T02, T03 and T04, each skip naming its owner. At module level the oracle imports only
    `tests._loop_loader`, `tests.test_driver_integration`, `tests._workspace` and the standard
    library, which all exist today (planning-discipline §6).
12. **Estimates (assumption, confidence medium).** Recent implementation units cost $0.2–0.8 against
    $2–5 planned. Units are planned at $2.00–3.00 and the close at the $5.00 floor
    (planning-discipline §5). The gate budget is the sum plus one re-attempt of the largest unit.

**Judge surfaces.** See decision 6. The close halts for `judge_edit_acknowledged`, which no unit
writes.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep commands run:**
  - `grep -n "fold_cumulative_on_rearm\|def emit_task_completed\|\"task_completed\"\|\"attempt_outcome\"\|re_arm_count\|cost_partial\|total_cost_usd\|output_tokens" specfuse/loop/loop.py`
  - `grep -rn "task_completed" specfuse/ scripts/ --include=*.py`
  - `grep -rln "cumulative_cost_usd\|attempts_lifetime" specfuse/ scripts/ plugins/ .specfuse/rules .specfuse/skills docs tests`
  - `grep -rn "cost_usd" specfuse/agent/` (the dollar cap's inputs)
  - `grep -n -i "cost analysis\|COST_ANALYSIS" specfuse/loop/closing_requirements.py specfuse/loop/lint_closing.py .specfuse/rules/close-discipline.md`
  - `grep -n "^def format_.*section" specfuse/loop/loop.py`
  - `grep -rn -i "cost_partial\|usage_partial\|settled_through\|recovered_cost\|unsettled\|modelUsage\|last_attempt_cost" specfuse/ .specfuse/rules plugins/specfuse/skills docs tests` (no hit)
- **Verdict:** found and extended, not rebuilt.
  - `fold_cumulative_on_rearm` with `detect_rearm_dispatch` is the pattern decision 1 follows: an
    explicit marker stamped with the effect ("a marker comparison, not an inference from a value that
    a fold can also produce as a side effect"), idempotent when called twice. Its seat, before
    `head_before` and committed so "a failed attempt's `git reset --hard head_before`" cannot erase
    it, is where the recovery reads. It is not reused as the fold target, for the reason in decision
    1(a).
  - `cost._events_cost_sum` / `wu_lifetime_cost_usd` ("sums `payload.cost_usd` across every
    `attempt_outcome` event … a source that already carries every dispatch cycle's cost exactly
    once") is the reader the recovery and `unit_cost_rows` extend. It is also why the budget brake
    needs no change.
  - `format_close_profile_section` / `format_verification_record_section`, appended by
    `prepare_unit_dispatch`, are the shape of `format_recorded_cost_section`.
  - The optional `permission_denials` payload key (FEAT-LOOP-2026-0259, "add no key for a run
    without a profile") is the shape of `usage_partial`.
  - No partial-usage marker, recovery of dead-process attempts or close cost helper exists (the last
    grep has no hit). The closing registry's `## Cost analysis` requirement (`close-e`) checks only
    that the heading is present and stays as it is (decision 4).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

- **What does each new check report on an input already in its intended final state?** Nothing is
  raised to `ERROR` and no "zero issues" predicate is added. The new marker is informational and
  never blocks. On a complete envelope, one with a numeric `total_cost_usd`, a `usage` block, and
  either no `modelUsage` or `modelUsage` output within 2× of `usage`, it is absent. One input changes
  meaning: `gate_eval`'s per-unit cost ratio now reads a frontmatter `cost_usd` that includes
  recovered attempts. On a unit with no dead-process attempts it reads exactly what it reads today.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0271/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0271/T02
        file: WU-02-settled-marker.md
        depends_on: [FEAT-LOOP-2026-0271/T01]
      - id: FEAT-LOOP-2026-0271/T03
        file: WU-03-usage-partial-marker.md
        depends_on: [FEAT-LOOP-2026-0271/T02]
      - id: FEAT-LOOP-2026-0271/T04
        file: WU-04-close-recorded-cost.md
        depends_on: [FEAT-LOOP-2026-0271/T03]
      - id: FEAT-LOOP-2026-0271/T05
        file: WU-05-docs-rules.md
        depends_on: [FEAT-LOOP-2026-0271/T04]
      - id: FEAT-LOOP-2026-0271/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0271/T05]
```

## Post-merge checklist

- On a real driver run, kill the driver process (Ctrl-C) after a unit's first attempt fails and
  its `attempt_outcome` is flushed, then re-run: the unit's `task_completed` carries
  `recovered_cost_usd` equal to the dead attempt's cost, and `cumulative_cost_usd` equals the sum of
  the unit's `attempt_outcome` costs.
- Capture one real `claude -p --output-format json` envelope from a session long enough to compact
  or to run a background task, and confirm that `modelUsage` is present with `outputTokens` per
  model. Confirm that decision 3's 2× factor separates its `usage` from its `modelUsage`. If not,
  adjust the factor in a bug fix.
- On a consumer, read the next close's `## Recorded cost` section and check that it names every
  attempt marked `usage_partial`.

## Notes

- Ceremony: five implementation units, one gate, one terminal `close` (planned substantive count 5,
  under the ≤ 12 single-gate line in `docs/methodology.md` §6).
- The feature ID was reserved by its own roadmap row. `ids confirm` lists only that reservation (this
  tree, the main worktree and `origin/main`'s roadmap). Its GitHub search was rate-limited at drafting
  time.
