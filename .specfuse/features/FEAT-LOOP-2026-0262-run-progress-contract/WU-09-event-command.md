---
id: FEAT-LOOP-2026-0262/T09
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
produces:
  - specfuse/loop/progress_events.py
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - specfuse/loop/agent_policy.py
  - specfuse/loop/arm_eval.py
  - .specfuse/agent-policy.yml.example
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - docs/getting-started.md
  - specfuse/loop/data/docs/getting-started.md
  - tests/test_progress_events.py
  - tests/test_progress_push_contract.py
  - tests/test_agent_policy_schema.py
produces_driver_helper:
  - emit
  - drain
runs_tests:
  - tests/test_judge_path_registry.py
  - tests/test_caller_check_ratchet.py
  - tests/test_agent_policy_key_ownership.py
  - tests/test_run_progress.py
  - tests/test_notify.py
  - tests/test_status_contract.py
  - tests/test_status_plan_contract.py
  - tests/test_scaffold_data_in_sync.py
model: opus
effort: high
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-25T01:30:19.815871+00:00
duration_seconds: 867.705
cost_usd: 3.48221
input_tokens: 110
output_tokens: 53411
---

# T09 — `escalation.event_command`: a coordinator hears about a run as it happens

**Objective.** Turn `GATE-03.md` clause 2 green: a command the project configures runs on
unit started, retry, unit completed, unit blocked, gate reached and stop, with the run's
identity and `halt_at` in its environment, and it never fails, slows or changes a run (handoff
item 6).

**Context.** `FEAT-LOOP-2026-0262/T09`; PLAN decisions 3 and 5; `PLAN.md` Notes, "Gate 3
sketch"; `GATE-02-REVIEW.md` "Constraint on gate 3". Today `escalation.notify_command` and the
webhook fire only at the stop (`progress.notify_stop`, `_run_notify_command`). Depends on T08:
the `halt_at` this unit reports is the one T08 fixed.

`progress_events.py` and `tests/test_progress_events.py` are new; every other `produces:` path
exists and this unit edits it.

- **Where it is configured: `escalation.event_command`.** The sketch wrote
  `progress.event_command`. A new top-level `progress:` key is an error in
  `agent_policy.validate_agent_policy` today ("unknown top-level key"), and
  `tests/test_agent_policy_key_ownership.py` fails when a top-level key ships with no owning
  skill, so that spelling also means rewriting the `derive-agent-policy` skill. The
  `escalation` block already holds `notify_command` with the same mechanism (argument list,
  environment, timeout) and is owned. So: add `event_command` to
  `_ESCALATION_KNOWN_KEYS`, validated like `notify_command` (a string). `GATE-03-REVIEW.md`
  asks the operator to acknowledge the spelling. `notify_command` and the webhook keep their
  meaning and stay stop-only; a project that sets both gets the stop from each, and the doc
  says so.
- **New module `specfuse/loop/progress_events.py`**, classified in `arm_eval.py`'s
  `NON_JUDGE_MODULES` ("runs the project's event command; no verdict reads it"), and added
  to `TestReportOnly`'s scan. Two public functions with real callers outside `tests/`:
  `emit(event, **fields)` and `drain(timeout)`; LEARNINGS `[FEAT-LOOP-2026-0247/G1-CLOSE]`
  and gate 2's Finding 3 are why `runs_tests:` names the two registry tests.
- **Events** (the value of `SPECFUSE_EVENT`, also passed as the last argument):

  | event | when | where it hooks |
  | --- | --- | --- |
  | `unit_started` | attempt 1 of a unit begins | `progress.begin_attempt` |
  | `retry` | attempt 2 or later begins | `progress.begin_attempt` |
  | `unit_completed` | a unit's outcome is `done` | where `task_completed` is built |
  | `unit_blocked` | a unit stops for a person (its status is written `blocked` or `blocked_human`, or a `human_escalation` names it) | the status write or escalation site; pick one site per cause and name it in `notes` |
  | `gate_reached` | the gate's status is written at its end | after the gate status write **and its outlook refresh** |
  | `stop` | the run ends | `progress.notify_stop`, after `stop_reason` is known |

- **Environment.** `SPECFUSE_EVENT`, `SPECFUSE_FEATURE`, `SPECFUSE_RUN_ID`,
  `SPECFUSE_WORK_UNIT`, `SPECFUSE_ATTEMPT`, `SPECFUSE_GATE`, `SPECFUSE_STATUS_FILE` (absolute
  path, so a command can read the whole file), `SPECFUSE_HALT_GATE`, `SPECFUSE_HALT_KIND`,
  `SPECFUSE_UNITS_LEFT`, `SPECFUSE_NEEDS_PERSON` (`true`, `false`, or empty for `null`),
  `SPECFUSE_MESSAGE` (one plain line), and on `stop` also `SPECFUSE_STOP_REASON` (the same
  value `notify_stop` computes). An absent value is the empty string, never the text `None`.
- **Where the run stops next comes from `halt_at`, never derived again.** The `SPECFUSE_HALT_*`
  and `SPECFUSE_UNITS_LEFT` values are copied from the run's current `halt_at` (the value
  STATUS.json carries at that moment). `progress_events.py` imports nothing from
  `stop_rules`, and compares no status literal. `stop` reports what happened in
  `SPECFUSE_STOP_REASON`; that includes the stops `halt_at` does not predict (an escalation,
  a broad-run failure, an error), which answers gate 2's open question 4.
- **Never fails, never slows.** A hook only enqueues (no subprocess on the driver's thread).
  One worker thread runs one command at a time, as `shlex.split(event_command) + [event]`,
  no shell, `stdin`/`stdout`/`stderr` to `DEVNULL`, killed after `EVENT_TIMEOUT_SECONDS = 10`.
  A failure logs a warning with the exception type or exit code only (the command text may
  hold a token, as in `_run_notify_command`). **Bursts coalesce:** while a command runs, a
  queued event of the same type for the same unit is replaced by the newer one;
  `unit_blocked`, `gate_reached` and `stop` are never dropped; past 64 queued events the
  oldest droppable one goes and a dropped count is logged. `stop` is delivered before the
  process exits: `drain(timeout)` waits at most `EVENT_TIMEOUT_SECONDS + 1` per remaining
  event, and never longer than `2 × EVENT_TIMEOUT_SECONDS` in all.
- **Nothing is written to `events.jsonl`, and no STATUS.json key is added.** The dispatcher is
  a reader of the run's state.
- **Docs.** `docs/status-file.md` gains a section "Events as they happen" (the table, the
  environment, the guarantees, that `halt_at` is what the run predicts and `STOP_REASON` what
  happened); `docs/getting-started.md`'s `notify_command` paragraph names `event_command`
  beside it; both packaged copies refreshed (`scripts/sync-scaffold.sh`). The example file
  `.specfuse/agent-policy.yml.example` gains a commented `event_command` line.

**Acceptance criteria.**

1. **Every event through the real driver.** `TestEventCommand` (skip removed) drives
   `loop.main()` over the real `run()`, as `tests/test_run_progress.py`'s `_Notified` does
   (`notify_stop`, and so `stop`, is called from `main()`, not `run()`). It configures
   `event_command` as a small Python script that appends its argv and `SPECFUSE_*` environment
   as one JSON line to a file in the test's temporary directory, and asserts, each on a named
   fixture: on `write_three_gate_feature` (`review`) with passing stub sessions, the sequence
   `unit_started`/`unit_completed` per unit, then `gate_reached` with `SPECFUSE_GATE=2`, then
   `stop` with `SPECFUSE_STOP_REASON=awaiting_review`; a stub session that fails attempt 1 and
   passes attempt 2 gives `retry` with `SPECFUSE_ATTEMPT=2`; `tests/test_run_progress.py`'s
   `_blocked_session` gives `unit_blocked` naming the unit, then `stop` with `halted`.
2. **`halt_at`, not a copy.** On `unit_started` and `gate_reached`, the `SPECFUSE_HALT_*` and
   `SPECFUSE_UNITS_LEFT` values equal STATUS.json's `halt_at` read at the same moment by the
   stub session or right after the gate write; a test that monkeypatches
   `stop_rules.next_stop` to return a different decision sees `SPECFUSE_HALT_KIND` follow;
   an AST scan asserts `progress_events.py` neither imports `stop_rules` nor compares a status
   literal (reuse `tests/test_status_plan_contract.py`'s `_literal_comparisons`), with a
   positive control snippet that the scan flags.
3. **Never fails, never slows** (`tests/test_progress_events.py`, unit-level, with a fake
   runner and clock where timing is asserted): a command that exits 3, one that does not
   exist and one that sleeps past the timeout each leave `loop.run()`'s return code and the
   bytes of `events.jsonl` equal to a run with no `event_command` (timestamps aside: compare
   event types, correlation ids and payload keys in order); `emit` returns in under
   50 ms while a command is running; a command that sleeps past the timeout is killed and the
   next event still runs; the coalescing rules above, each with a test; `drain` returns
   within its bound with a hung command.
4. **Validation.** `validate_agent_policy` accepts a string `escalation.event_command` and
   reports an error for a non-string one (test in `tests/test_agent_policy_schema.py`);
   `tests/test_agent_policy_key_ownership.py` passes unedited (no top-level key added).
5. **Existing behaviour unchanged.** `tests/test_run_progress.py` (incl.
   `TestStopNotification`) and `tests/test_notify.py` pass unedited; `notify_command` still runs
   once, at the stop only.

**Do not touch.** `specfuse/loop/stop_rules.py`. `tests/test_halt_decisions_pinned.py`.
`notify_command`'s and the webhook's behaviour. Event payloads and STATUS.json keys (none
added, none changed). `herdr.py`.

**Verification.** The narrow tier for `implementation`, plus this command, which passes:
`python3 -m unittest tests.test_progress_events tests.test_progress_push_contract tests.test_status_contract tests.test_status_plan_contract tests.test_run_progress tests.test_notify tests.test_agent_policy_schema tests.test_agent_policy_key_ownership tests.test_judge_path_registry tests.test_caller_check_ratchet tests.test_scaffold_data_in_sync -b`.

**Escalation triggers.** If an event cannot be reported without a new STATUS.json key or
event payload field, or without deciding where the run stops outside `halt_at`, report a
fenced `result` block (`status: blocked`) naming the event and what it needs. If AC2's
`SPECFUSE_HALT_*` differs from STATUS.json's `halt_at` at the same moment, block with both
values; do not adjust either side to match.
