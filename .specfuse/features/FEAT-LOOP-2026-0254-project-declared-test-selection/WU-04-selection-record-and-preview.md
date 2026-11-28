---
id: FEAT-LOOP-2026-0254/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - build_attempt_gate_events
  - narrow_fallback_note
  - main
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-28T23:28:15.964676+00:00
duration_seconds: 262.446
cost_usd: 0.805689
input_tokens: 30
output_tokens: 21196
---

# T04 — each attempt records its selection, and a session can preview it

**Objective.** Turn Definition-of-done clauses 5 and 7 green.

**Context.** `FEAT-LOOP-2026-0254/T04`; decisions 5 and 6 in `PLAN.md`; LEARNINGS
`[FEAT-LOOP-2026-0109/G3]`.

- In `specfuse/loop/loop.py`, resolve the selection once per gate and keep its parts (per source items, `narrowed`,
  `unmapped`) so the command, the note and the event read the same result.
- `build_attempt_gate_events` adds `selection` to the `gate_result` payload of a gate declaring
  `narrow_command` (phase `attempt`), the way it copies `cached`. `driver-event.schema.json`
  constrains event types only; confirm and leave it unchanged.
- `narrow_fallback_note` names the unmapped paths (at most 10, plus a count of the rest) when
  they caused the fallback, and keeps its existing wording otherwise.
- `specfuse run --show-narrow <WU-ID>`: load the unit, resolve each narrow-tier gate declaring
  `narrow_command` against the current working tree, print `<gate>: <command>` per gate, exit 0.
  It takes no run lock and writes nothing: not the feature folder, not `STATUS.json`, not git.

**Acceptance criteria.**

1. `tests.test_declared_test_selection.TestSelectionRecorded` fails on HEAD and passes after
   (remove its skip): a narrowed attempt's `gate_result` has `selection.narrowed: true` and each
   source's items; an unmapped change gives `narrowed: false` and `unmapped` sorted; a gate
   without `narrow_command` has no `selection`; the fallback note names the unmapped path, and
   12 unmapped paths list 10 plus "and 2 more". The RESULT's notes give the one command the close
   will use to count narrowed and fallback attempts over `events.jsonl`.
2. `TestShowNarrow` passes: the printed command equals the command the stub runner records when
   `verify()` runs on the same tree; the feature folder, `STATUS.json` and `git status
   --porcelain` are unchanged afterwards.
3. `python3 -m unittest tests.test_gate_timings tests.test_run_gate_result_wiring tests.test_narrow_fallback_warning tests.test_gate_parallel_cache -b` passes.

**Do not touch.** Selection rules (T01–T03), except to return their parts. Docs (T05). The
broad run and baseline probe events.

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If `--show-narrow` cannot resolve the selection without writing (for
example, the changed-path listing needs a lock), block and name the write.
