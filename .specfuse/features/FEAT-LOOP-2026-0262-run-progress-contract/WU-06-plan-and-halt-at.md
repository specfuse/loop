---
id: FEAT-LOOP-2026-0262/T06
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_status_plan_contract.py
  - tests/test_status_contract.py
  - tests/test_parallel_dispatch_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T21:31:57.983397+00:00
duration_seconds: 696.642
cost_usd: 1.058337
input_tokens: 2
output_tokens: 69
---

# T06 — `plan` and `halt_at` in STATUS.json, from `stop_rules`

**Objective.** Turn `GATE-02.md` clause 3 green: STATUS.json tells a reader what is left and
where this run stops, computed by the same functions the driver decides with (T05).

**Context.** `FEAT-LOOP-2026-0262/T06`; PLAN decisions 2, 3 and 6; `GATE-02.md` clause 3.
Every `produces:` path exists already (gate 1 or earlier; T04 created the skeleton of
`tests/test_status_plan_contract.py`); this unit edits them.

- **`plan`**: `{gate, gates: [{gate, status, units: [{id, status, type}]}]}`, built from the
  driver's own `load_graph` and the units' front matter. `gate` is the gate this run entered.
- **`halt_at`**: `{gate, kind, unit, units_left, arms_next, needs_person, reason}`, the value
  of `stop_rules.next_stop(...)`, nothing else:
  - `kind`: `arm` (entered gate has drafts, P2) | `human` (P3) | `budget` (P4) | `blocked`
    (P5) | `gate_end` (every unit of the gate done, P6/P7) | `done` (terminal gate end or all
    gates passed, P1/P8).
  - `unit`: the unit it stops before, for `human`, `budget` and `blocked`; else `null`.
  - `units_left`: units this run still dispatches before the stop.
  - `arms_next`: for `gate_end` only: `false` when `autonomy_default` is not `auto`; under
    `auto`, the arm predicate's `would_arm` when the next gate's drafts already exist, `null`
    when they do not yet (plan-next writes them at gate end). `null` for other kinds.
  - `needs_person`: `true` for `arm`, `human`, `budget`, `blocked`, and `gate_end` with
    `arms_next: false`; `false` for `done` and `gate_end` with `arms_next: true`; `null` when
    `arms_next` is `null`.
  - The doc states that `halt_at` is the stop reached **if every remaining unit passes**; an
    attempt that escalates, a broad-run failure, the driver-restart halt and the terminal
    judge-editing stop are not predicted.
- Recompute `plan` and `halt_at` at `begin_run`, after each unit outcome, and after each gate
  status write; a heartbeat beat reuses the last value (the arm predicate reads the tree).
  `progress.py` imports `stop_rules` (allowed: report reads decision, not the reverse).
- `docs/status-file.md` documents both keys; refresh the packaged copy with
  `scripts/sync-scaffold.sh` (LEARNINGS `[FEAT-LOOP-2026-0250/T04]`).
- `tests/test_parallel_dispatch_oracle.py` `TestObservable` byte-compares STATUS.json after
  removing gate 1's eight keys; it must also remove `plan` and `halt_at`, asserting each
  present first (LEARNINGS `[FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE]`, the "name the tests
  that pin the old shape" rule). Name the edit in the result block.
- `tests/test_status_plan_contract.py` is gate 2's oracle module; T04 left it as a skeleton
  with both classes skipped. This unit writes `TestPlanAndHaltAt` (skip removed) and keeps
  `TestEta` `unittest.skip`-ped naming T07.

**Acceptance criteria.**

1. **The oracle scenario.** `TestPlanAndHaltAt` builds a three-gate fixture (gate 1 `passed`,
   gate 2 armed with pending units, gate 3 `draft`, `autonomy_default: review`; reuse T04's
   fixture builder or `tests/test_arm_wiring.py`'s `write_armable_feature`), reads STATUS.json
   at the first write after `begin_run` and before any dispatch, then lets `loop.run()` finish
   with passing stub sessions. It asserts: `halt_at` is `{gate: 2, kind: gate_end, arms_next:
   false, needs_person: true}`; `units_left` equals the number of units the run then
   dispatched; afterwards gate 2 is `awaiting_review`, every gate 3 unit is still `draft`, and
   no `gate_auto_armed` event was written; `plan` lists all three gates with their statuses.
2. **Positive control.** The same fixture with `autonomy_default: auto` and a clean predicate
   reports `arms_next: true`, `needs_person: false`, and the driver then arms gate 3.
3. **Same code, not a copy.** For each `stop_rules` function `next_stop` composes, a test
   monkeypatches it to return a different decision and sees `halt_at` change accordingly; an
   AST scan asserts that the functions this unit adds to `progress.py` contain no comparison
   against `"draft"`, `"passed"`, `"awaiting_review"`, `"blocked_human"` or `"auto"`
   (`plan` copies statuses, it does not compare them). The pre-existing `_stop_reason`
   (~490), which describes a stop after it happened, is out of the scan; name it as exempt in
   the test.
4. One test per other `kind` (`arm`, `human`, `budget`, `blocked`, `done`) reads `halt_at`
   from STATUS.json on the matching T04 fixture.
5. `tests.test_status_contract.TestDocumentedKeys` passes with both keys documented, and
   additionally asserts that `plan` and `halt_at` are each written in its collecting run (the
   reverse direction, for the keys this gate adds).
6. `python3 -m unittest tests.test_halt_decisions_pinned tests.test_stop_rules tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b`
   passes.

**Do not touch.** `tests/test_halt_decisions_pinned.py`. `specfuse/loop/stop_rules.py`'s
decisions (call them; if one is missing what `halt_at` needs, see the escalation trigger).
The meaning of any existing STATUS.json key. Event payloads.

**Verification.** The narrow tier for `implementation`, plus AC6's command.

**Escalation triggers.** If `halt_at` needs a decision `stop_rules` does not expose, block
rather than writing the rule in `progress.py`: report a fenced `result` block
(`status: blocked`) naming the decision. If AC1's driver outcome differs from `halt_at` on the
same fixture, block with both values; do not adjust either side to match.
