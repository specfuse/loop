---
id: FEAT-LOOP-2026-0272/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
effort: high
produces_driver_helper:
  - assert_contract_changes_planned
produces:
  - specfuse/loop/closing_requirements.py
  - specfuse/loop/lint_closing.py
  - specfuse/loop/loop.py
  - tests/test_close_profile_contract_check.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:31:48.159198+00:00
duration_seconds: 476.466
cost_usd: 1.522256
input_tokens: 96
output_tokens: 39942
---

# T04 — the planned-versus-shipped contract check, and the halt for an unplanned change

**Objective.** Under `light`, a close's consumer-visible changes are each tagged planned (with a
quote the plan contains) or unplanned; a mis-tagged list fails the close's lint and guard, and an
unplanned change stops the close for a person before the judge, unless the operator already
acknowledged it.

**Context.** `FEAT-LOOP-2026-0272/T04`; `GATE-01.md` clause 5; PLAN.md decisions 5, 18. In
`specfuse/loop/closing_requirements.py`, add close-p (`profiles={"light"}`, pre-squash,
`enforced_by="assert_contract_changes_planned"`) and the pure helpers beside
`find_consumer_visible_section` / `consumer_visible_section_is_na`: parse the section's bullets
into (change, tag, quote) and return the malformed and the unplanned ones; the quote match
collapses whitespace and ignores case over `PLAN.md`, `GATE-*.md` and the feature's non-closing
unit files. In `specfuse/loop/loop.py`, add the guard to `CLOSING_ASSERTIONS_BY_TYPE["close"]`; in
`specfuse/loop/lint_closing.py`, a checker in `_CHECKS`, and a NOTE per unplanned change. Halt: after
`assert_closing_deliverables` passes for a terminal `close` and before the judge is dispatched,
unplanned changes not named in the close unit's `contract_changes_acknowledged` set the unit
`blocked_human` through `escalate_unit` with an event naming them, the way
`stop_for_terminal_judge_edit` does; no attempt is consumed. Test patterns:
`tests/test_closing_deliverable_guard.py`, the judge-edit stop tests (`grep -ln stop_for_terminal_judge_edit tests/*.py`).

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_contract_check.py::ContractTaggingTest::test_planned_quote_absent_from_plan_fails`
   (new) fails on HEAD.
2. `ContractTaggingTest`, under `light`: a bullet tagged `planned:` with a quote found in `PLAN.md`
   passes, and one found in a `GATE-01.md` passes; a quote found nowhere, an untagged bullet and an
   absent section each fail with a reason naming the bullet or the heading; the `n/a` line passes.
   Under `full` the same malformed section produces no close-p finding.
3. `UnplannedHaltTest`: an `unplanned` bullet on a light terminal close whose guards pass leaves the
   unit `blocked_human` with an event and an escalation message naming the change, before any
   judge dispatch; `lint --closing` exits 0 and prints a NOTE naming it. With
   `contract_changes_acknowledged` naming the change, the close proceeds to the judge.
4. The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
   `tests.test_close_profile_readers`, `tests.test_closing_requirements`, `tests.test_lint_closing`,
   `tests.test_closing_deliverable_guard`, `tests.test_closing_guard_contracts`.

**Do not touch.** close-k and the changelog readers; `judge.py`; the judge-edit stop itself; the
`full` meaning of §3.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If no seat exists between the closing guards and the judge dispatch where a
halt consumes no attempt, block naming the nearest seat and what it would cost. If
`assert_contract_changes_planned` is absent from the files you edited, emit `status: blocked`.
