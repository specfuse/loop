---
id: FEAT-LOOP-2026-0262/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - tests/test_halt_decisions_pinned.py
  - tests/test_status_plan_contract.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-24T21:17:46.859158+00:00
duration_seconds: 173.235
cost_usd: 0.537163
input_tokens: 32
output_tokens: 14205
---

# T04 — pin today's stop and arm decisions with characterization tests

**Objective.** Record, as tests that pass on today's tree, every decision the driver makes
about where a run stops and whether it arms the next gate. Nothing is extracted or changed in
this unit (PLAN decision 2): these tests are the reference T05's extraction must keep green
without edits, and the definition of what `halt_at` (T06) reports.

**Context.** `FEAT-LOOP-2026-0262/T04`; PLAN decision 2; `GATE-02.md` clause 1.

Each `specfuse run` process runs **one gate** and returns: `main()` calls `run()` once
(`loop.py` ~17418), and `run()` returns after its gate's end, also after an auto-arm. The
decisions to pin, with today's sites in `specfuse/loop/loop.py` (line numbers approximate):

| pin | decision | site |
| --- | --- | --- |
| P1 | which gate a run enters: the first gate whose status is not `passed`; none → "feature complete", rc 0, nothing dispatched | `run`, ~14459 |
| P2 | the entered gate has `draft` units → nothing dispatched, rc 2 | ~14625 |
| P3 | a `human` unit is reached → `halt_for_human_unit`, no session spawned | ~14870 |
| P4 | the gate's spend has reached `cost_budget_usd` before the next unit → gate `awaiting_review`, `human_escalation` `gate_budget_exceeded`, rc 1 | ~14740, `_should_halt_for_budget` ~4470 |
| P5 | a unit already `blocked_human` in the entered gate: what the run dispatches (units not depending on it) and where it stops | `ready` ~14186 and the code after the dispatch loop |
| P6 | gate end with `autonomy_default` other than `auto` (`review`, `supervised`, absent): gate `awaiting_review`, `gate_reached`, next gate's drafts stay `draft`, no `gate_auto_armed`, rc 0 | ~16740 |
| P7 | gate end with `autonomy_default: auto`: arms the next gate (drafts → `pending`, `gate_auto_armed`) exactly when the arm predicate's `would_arm` is true; with a non-clean predicate (e.g. a `judge_editing` hit) arms nothing; rc 0 and no unit of the next gate is dispatched in the same process | ~16755 |
| P8 | the terminal gate's end, and a re-run on a gate already `awaiting_review` with every unit done | ~16860, ~14705 |

Fixtures: drive each pin through `loop.run()` with a stubbed agent session and stub gate
commands. Reuse `tests/test_arm_wiring.py`'s `write_armable_feature` (it already builds
multi-gate features with an autonomy dial and a clean or dirty predicate) and
`tests/test_status_contract.py`'s run harness; name the fixture each pin uses in its test's
docstring (LEARNINGS `[FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE]`, the "name the fixture
that reaches X" rule). Each test asserts the observable outcome only: `run()`'s return code,
which units were dispatched and in what order, each gate's and unit's status on disk
afterwards, and the event types written (`gate_reached`, `gate_auto_armed`,
`human_escalation` with its `reason`). It does not assert on printed text.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_halt_decisions_pinned -v -b` passes on the current tree,
   with at least one test per pin P1–P8 and one per `autonomy_default` value under P6
   (`review`, `supervised`, absent). Each test's docstring names its pin and its fixture.
2. P7 has a positive control: the same fixture with a clean predicate arms the next gate and
   with a `judge_editing` hit arms nothing, so the test can tell the two apart.
3. Where today's behaviour surprised you (it differs from the table above, or from the hub's
   reading in `PLAN.md`), the test pins what the code does, and the result block's `notes`
   says which pin and how. No pin asserts what the code "should" do.
4. The module runs in under 60 s on this machine; the result block's `notes` gives the
   measured time (the broad `tests` gate ran 1730 s of its 1800 s ceiling in gate 1).
5. `tests/test_status_plan_contract.py` exists as gate 2's oracle skeleton: a
   `TestPlanAndHaltAt` class and a `TestEta` class, each with one placeholder test and
   `unittest.skip` naming the unit that fills it (T06 and T07). Gate 2's `feature_oracle`
   imports this module, so without it the oracle errors on every unit before T06 (attempts 1
   and 2 of this unit were refused for exactly that; operator fix, 2026-12-24).

**Do not touch.** Any file under `specfuse/`: this unit observes, it does not change. Other
test modules.

**Verification.** The narrow tier for `implementation`, plus AC1's command.

**Escalation triggers.** If a pin cannot be reached through `loop.run()` with a stub session
(not by monkeypatching the decision itself), report the block as a fenced `result` block
(`status: blocked`) naming the pin and what stands in the way; do not pin it at a helper
silently. If two runs of the same fixture give different outcomes, block with both.
