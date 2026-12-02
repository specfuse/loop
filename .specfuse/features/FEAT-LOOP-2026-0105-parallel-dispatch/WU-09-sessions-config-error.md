---
id: FEAT-LOOP-2026-0105/T09
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.50
produces:
  - specfuse/loop/loop.py
  - tests/test_parallel_dispatch_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T13:00:59.766355+00:00
duration_seconds: 957.688
cost_usd: 0.44442
input_tokens: 10
output_tokens: 2029
---

# T09 — a bad `max_parallel_sessions` stops the run before any unit is dispatched

**Objective.** Turn the validation half of Definition-of-done clause 9 green. Inserted after
T08 blocked: no unit owned this check (decision 3 in `PLAN.md`: "an invalid value is a
CONFIGURATION ERROR, validated where `max_parallel` is").

**Context.** `FEAT-LOOP-2026-0105/T09`. Today `resolve_max_parallel_sessions` in
`specfuse/loop/loop.py` turns any bad value into 1, and `order_gate_set` validates
`defaults.max_parallel` (FEAT-LOOP-2026-0253/T04) but not `defaults.max_parallel_sessions`.
Measured by T08's session: values `0`, `-1`, `"3"`, `True` and `2.5` each resolve to 1 with no
error.

- In `order_gate_set`, beside the `max_parallel` check, raise the same `ValueError` shape for a
  `defaults.max_parallel_sessions` that is present and not an integer of at least 1 (`bool` is
  not an integer here, as for `max_parallel`). The existing callers already turn that into
  `CONFIGURATION ERROR: ... in .specfuse/verification.yml`; reuse them, add no new message path.
- Make sure the check fires before any agent session starts. If the first place
  `order_gate_set` runs in `loop.run()` is after the first dispatch, add the same check where
  the run reads `max_parallel_sessions` before launching anything, reusing the one validator.
- Leave `resolve_max_parallel_sessions` as is: absent still means 1.

**Acceptance criteria.**

1. A new `TestConfigError` class in `tests/test_parallel_dispatch_oracle.py` fails on HEAD and
   passes after: for each of `0`, `-1`, `"3"`, `True` and `2.5`, `loop.run()` returns non-zero,
   its output contains `CONFIGURATION ERROR`, `.specfuse/verification.yml` and
   `max_parallel_sessions`, and the stub `dispatch_fn` is never called. An absent key and `3`
   both dispatch normally.
2. `python3 -m unittest tests.test_parallel_dispatch_oracle -b` passes in full.

**Do not touch.** `resolve_max_parallel` and the `max_parallel` error text; any file other than
the two named in `produces`.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If no point exists before the first dispatch where the verification
config is read, block and name where it is first read rather than restructuring start-up.
