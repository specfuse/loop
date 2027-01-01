---
id: FEAT-LOOP-2026-0271/T03
type: implementation
status: done
planned_cost_usd: 2.50
model: sonnet
effort: high
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/events_stats.py
  - tests/test_unit_cost_oracle.py
  - tests/test_usage_partial.py
runs_tests:
  - tests/test_cost_tracking.py
  - tests/test_session_profile_denials.py
  - tests/test_attempt_outcome_emission.py
  - tests/test_attempt_outcome_contract.py
  - tests/test_events_stats.py
  - tests/test_driver_event_registry_covers_emitters.py
gate_set: code
driver_version: 0.38.0
started_at: 2027-01-01T16:48:20.846006+00:00
attempts: 1
duration_seconds: 226.618
cost_usd: 0.702717
input_tokens: 36
output_tokens: 16899
cost_settled_through: 2027-01-01T16:52:07.590639+00:00
---

# T03 — an attempt whose usage was not read in full says so

**Objective.** An `attempt_outcome` carries `usage_partial: true` and a `usage_partial_reason` when
its session's usage could not be read in full, and estimate calibration stops counting an unread
cost as $0.

**Context.** `FEAT-LOOP-2026-0271/T03`; `GATE-01.md` clause 3 and its flag-scope table; PLAN.md
decisions 3, 7, 8. The three reasons and their exact conditions are in decision 3. `no_envelope` is
set in `dispatch()` when cost tracking is on and `parse_claude_json_output` returned no usage: return
a usage dict holding only the two marker keys, so `is_zero_token_attempt` (no `input_tokens` key)
behaves as it does for `None`. `no_total_cost` and `tokens_not_running_total` are set inside
`parse_claude_json_output`'s returned dict. Read `modelUsage` tolerantly (a dict of model name to a
dict with an integer `outputTokens`), and treat any other shape as absent. `emit_attempt_outcome`
copies the two keys into the payload only when set, as it does `permission_denials`. In
`events_stats.collect`, attempts marked `no_envelope` or `no_total_cost` stay out of
`passing_costs` and `waste`, and each type bucket gains `cost_unread` (their count). No new event
type. Un-skip `PartialUsageMarkedTest` in the oracle. It drives `loop.run` with the real `dispatch`,
with the session's stdout replaced by non-JSON text at the narrowest seam available (a stub
`CLAUDE_CMD` script that also writes the deliverable, or the `subprocess.run` call `dispatch`
makes), and asserts the event.

**Acceptance criteria.**

1. Red first: `tests/test_usage_partial.py::UsagePartialReasonTest::test_non_json_session_output_marks_no_envelope`
   (new) fails on HEAD.
2. `UsagePartialReasonTest`: each reason fires on its input. It does not fire on a complete envelope,
   on a `modelUsage` output sum of at most 2× `usage.output_tokens`, or with cost tracking off.
   `tests/test_cost_tracking.py::TestParseClaudeJsonOutput` passes unchanged.
3. `tests/test_usage_partial.py::EventsStatsCostUnreadTest`: a passed `no_envelope` attempt is left out
   of the median and counted in `cost_unread`. A passed `tokens_not_running_total` attempt is kept.
4. The test in criterion 1 passes, `PartialUsageMarkedTest` passes, and so do the `runs_tests:`
   modules.

**Do not touch.** The recovery and `write_cost_to_wu` (T01, T02); `specfuse/agent/invoke.py` and
the judge session's usage (out of scope, decision 3); `specfuse/loop/data/schemas/driver-event.schema.json`
(decision 7); `prepare_unit_dispatch` (T04).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If the `attempt_outcome` contract test treats a new optional payload key as a
break, block with its assertion: PLAN.md decision 7 assumed payload keys are additive. If an existing
test asserts `dispatch()` returns `None` usage on non-JSON output with cost tracking on, block: that
pins the behaviour decision 3 changes.
