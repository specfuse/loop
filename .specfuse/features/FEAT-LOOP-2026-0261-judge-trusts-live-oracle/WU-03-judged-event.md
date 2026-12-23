---
id: FEAT-LOOP-2026-0261/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces_driver_helper:
  - judge_close
produces:
  - specfuse/loop/loop.py
  - tests/test_judge_driver_oracle_event.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T14:33:23.158706+00:00
duration_seconds: 120.285
cost_usd: 0.302159
input_tokens: 34
output_tokens: 6254
---

# T03 — the `judged` event records what was trusted

**Objective.** Let a later review tell criteria the judge re-ran from criteria it took from the
driver's record.

**Context.** `FEAT-LOOP-2026-0261/T03`; `GATE-01.md` clause 4; PLAN.md decision 6. `judge_close`
builds the `judged` payload and returns it on every path, including the ones where no judge ran.
Surfaces: `specfuse/loop/loop.py`, `judge_close`: add `driver_oracle` (`{"trusted": bool,
"reason": str | None}`, from T02's decision) on every path that reaches the decision, and
`settled_by_driver_record` (the parsed list, `[]` when none or when no judge answered). Paths that
return before the decision (judge disabled, no start SHA) keep their payload as today. If the
event-type registry or a payload schema pins `judged`'s keys, extend it.

**Acceptance criteria.**

1. Red, then green: `tests/test_judge_driver_oracle_event.py` (new; classes
   `TrustedPayloadTest`, `UntrustedPayloadTest`, `EarlyReturnUnchangedTest`) fails on HEAD before
   the code and passes after it, together with `tests.test_judged_event_points_at_findings`,
   `tests.test_judge_close_path` and `tests.test_judge_driver_oracle_conditions`.
2. `TrustedPayloadTest` and `UntrustedPayloadTest` (clause 4): a trusted close whose stub judge
   lists `T01#1` yields `driver_oracle == {"trusted": True, "reason": None}` and
   `settled_by_driver_record == ["T01#1"]`; an untrusted close yields `trusted: False` with its
   reason and an empty list; both keep every key the payload has on HEAD.
3. `EarlyReturnUnchangedTest` (clause 4): with `judge_disabled: true`, and with no resolvable
   start SHA, the payload equals HEAD's for the same inputs.

**Do not touch.** `judge.py`; verdict handling; `lint_plan.py`, templates and docs (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If a consumer of `judged` events (`events_stats`, a report) reads the
payload by exact key set and the new keys break it, extend that reader and say so in the RESULT.
