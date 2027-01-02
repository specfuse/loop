---
id: FEAT-LOOP-2026-0271/T04
type: implementation
status: done
planned_cost_usd: 3.00
model: sonnet
effort: high
produces:
  - specfuse/loop/cost.py
  - specfuse/loop/loop.py
  - tests/test_unit_cost_oracle.py
  - tests/test_close_recorded_cost.py
produces_driver_helper:
  - format_recorded_cost_section
runs_tests:
  - tests/test_cost_lifetime.py
  - tests/test_fold_contract_documented.py
  - tests/test_caller_check_ratchet.py
  - tests/test_judge_path_registry.py
gate_set: code
driver_version: 0.38.0
started_at: 2027-01-01T16:52:07.980096+00:00
attempts: 1
duration_seconds: 207.394
cost_usd: 0.651896
input_tokens: 38
output_tokens: 14592
cost_settled_through: 2027-01-01T16:55:35.487499+00:00
---

# T04 — the close is told each unit's recorded cost and every partial attempt

**Objective.** A `close` or `close-intermediate` session's prompt carries a `## Recorded cost`
section. It gives each substantive unit of the gate its attempts, recorded cost (recovered attempts
included) and plan, and names each attempt marked `usage_partial` with what its reason leaves
untrusted, so `## Cost analysis` can count and name them instead of trusting their figure.

**Context.** `FEAT-LOOP-2026-0271/T04`; `GATE-01.md` clause 4; PLAN.md decision 4. In `cost.py`, add
`unit_cost_rows(events_path, wu_ids)`. For each id it returns `attempts` (its `attempt_outcome` count),
`cost_usd` (their sum) and `partial` (a list of `{attempt, timestamp, reason}`). It stays
dependency-light and never raises, like `_events_cost_sum`. In `loop.py`, add
`format_recorded_cost_section(wu, feature_dir)`, shaped like `format_verification_record_section`: `""`
for any other type, or when the gate cannot be read from the id. The gate's units come from the PLAN
graph (`plan_baseline.load_plan_graph`), minus closing units. `planned_cost_usd` comes from each unit's
frontmatter. Per reason, say what is untrusted: `no_envelope` and `no_total_cost` mean the spend is
unknown (recorded $0); `tokens_not_running_total` means the token counts are low and the cost stands.
End with one instruction: in `## Cost analysis`, state how many attempts are partial, name each, and
do not present an unread figure as the spend. `prepare_unit_dispatch` appends it after
`format_verification_record_section`. Un-skip `CloseToldRecordedCostTest` in the oracle.

**Acceptance criteria.**

1. Red first: `tests/test_close_recorded_cost.py::RecordedCostSectionTest::test_close_prompt_names_partial_attempt`
   (new) fails on HEAD.
2. `RecordedCostSectionTest`: the fixture gate has one unit with a recovered dead attempt and one with a
   `no_envelope` attempt. The section lists both units with the right attempt counts and costs. It
   names the partial attempt by unit, attempt number and reason. It holds the instruction. It is the
   same for `close-intermediate`, and `""` for `implementation`. `unit_cost_rows` returns the same
   figures.
3. `CloseToldRecordedCostTest` (in `tests/test_unit_cost_oracle.py`, un-skipped): a terminal close
   dispatched through `loop.run` after such a gate receives the section in its prompt.
4. The test in criterion 1 passes, `CloseToldRecordedCostTest` passes, and so do the `runs_tests:`
   modules.

**Do not touch.** `specfuse/loop/closing_requirements.py` and `specfuse/loop/lint_closing.py` (no new
check, decision 4); `specfuse/loop/judge.py`; the recovery and the marker (T01–T03).

**Verification.** The narrow tier for `implementation`;
`python3 -c "from specfuse.loop.cost import unit_cost_rows"`.

**Escalation triggers.** If the caller ratchet flags `unit_cost_rows` or `format_recorded_cost_section`,
give it a real caller; never add it to the ratchet's `BASELINE`. If `unit_cost_rows` is absent from the
files you edited, emit `status: blocked`.
