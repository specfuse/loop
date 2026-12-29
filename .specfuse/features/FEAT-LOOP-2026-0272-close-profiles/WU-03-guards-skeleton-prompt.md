---
id: FEAT-LOOP-2026-0272/T03
type: implementation
status: done
attempts: 2
planned_cost_usd: 4.50
effort: high
produces_driver_helper:
  - format_close_profile_section
produces:
  - specfuse/loop/closing_requirements.py
  - specfuse/loop/loop.py
  - tests/test_close_profile_readers.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T03:29:15.557747+00:00
duration_seconds: 151.733
cost_usd: 0.667796
input_tokens: 52
output_tokens: 14679
---

# T03 — close-intermediate, the dispatch skeleton and the close's prompt read the profile

**Objective.** Every reader named in PLAN.md decision 6 takes the profile from
`effective_close_profile`, for `close-intermediate` as well as `close`, and a light close's session
starts with the shape and the instructions of a light close.

**Context.** `FEAT-LOOP-2026-0272/T03`; `GATE-01.md` clauses 3 (close-intermediate) and 4; PLAN.md
decisions 11, 12, 20, 22. In `specfuse/loop/closing_requirements.py`, close-intermediate-b gains
`profiles={"full"}`; T01's guard filter in `assert_closing_deliverables` and the lint loop then
cover it with no further code. In `specfuse/loop/loop.py`, skeleton: `precreate_dispatch_skeleton`
→ `_precreate_retrospective_stub`; under an effective `light`, append `## Measurements` and `## Consumer-visible contract changes` (each only when its
heading is absent; use `judge.MEASUREMENTS_SECTION` and `closing_requirements.CONSUMER_VISIBLE_HEADING`)
and skip the failure-class summary; under `full`, unchanged. Prompt: `prepare_unit_dispatch` appends
sections to `wu.body` (the re-verification worklist is the pattern); add
`format_close_profile_section(wu, feature_dir)` and append its `## Close profile` section for `close` / `close-intermediate` naming the profile, the reason, the required artifacts,
and that the narrative retrospective and `LEARNINGS-pending.md` are optional under `light`. Under
`full`, the section names `full` and its reason in one line and nothing else. Test patterns:
`tests/test_dispatch_skeleton.py`, `tests/test_loop_criteria_skeleton.py`.

**Acceptance criteria.**

1. Red first: `tests/test_close_profile_readers.py::LightSkeletonTest::test_light_close_skeleton_has_measurements_and_contract_headings`
   (new) fails on HEAD.
2. `LightSkeletonTest`: an adopted on-plan close gets both headings once across two calls, and no
   `### Failure-class breakdown` when a failed attempt exists; a standalone close's
   `RETROSPECTIVE.md` is byte-identical to HEAD's skeleton for the same fixture. `PromptSectionTest`:
   after `prepare_unit_dispatch` (prep and oracles stubbed), a light close's body contains
   `## Close profile` naming `light` and `LEARNINGS-pending.md` as optional, a full close's names
   `full`, and an implementation unit's body has no such section. `IntermediateLightTest`: an
   adopted on-plan close-intermediate without a lesson passes `lint --closing` and
   `assert_closing_deliverables`; a standalone one fails naming close-intermediate-b.
3. The test in criterion 1 passes, and so do, by name: `tests.test_close_profile_oracle`,
   `tests.test_close_profile_resolution`, `tests.test_dispatch_skeleton`,
   `tests.test_loop_criteria_skeleton`, `tests.test_closing_requirements`,
   `tests.test_lint_closing`, `tests.test_closing_deliverable_guard`.

**Do not touch.** `lint_plan.py` (T02); the contract section's tagging and check (T04: this unit
creates the heading only); `plan-next` dispatch (T05); `adopt_feature.py` and docs (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** If a test pins the exact prompt body of a close and fails under `full`, the
full section is longer than one line: shorten it, never the test. If the skeleton cannot know the
gate's off-plan state at dispatch, block naming the missing input.
