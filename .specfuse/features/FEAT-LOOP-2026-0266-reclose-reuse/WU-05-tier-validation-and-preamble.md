---
id: FEAT-LOOP-2026-0266/T05
type: implementation
status: done
planned_cost_usd: 2.50
effort: medium
produces_driver_helper:
  - order_gate_set
produces:
  - specfuse/loop/loop.py
  - tests/test_gate_tier_values.py
runs_tests:
  - tests/test_close_suite_oracle.py
  - tests/test_gate_timeout_seconds.py
  - tests/test_loop_gate_needs.py
  - tests/test_tiered_verification_e2e.py
  - tests/test_dispatch_preamble_rules_pointer.py
  - tests/test_loop_caveman_preamble.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:39:51.614596+00:00
attempts: 1
duration_seconds: 81.287
cost_usd: 0.207558
input_tokens: 22
output_tokens: 4351
---

# T05 — an unknown tier is a configuration error, and the session is told not to run `tier: close`

**Objective.** A mistyped `tier:` stops the run with a configuration error instead of silently
running a gate in every tier, and the dispatch preamble tells every session that `tier: close`
gates, like `tier: broad` ones, are the driver's.

**Context.** `FEAT-LOOP-2026-0266/T05`; `GATE-01.md` clauses 1 (validation) and 7 (preamble);
PLAN.md decisions 7, 8. In `specfuse/loop/loop.py`, `order_gate_set` raises `ValueError` for a gate
whose `tier` is present and not in `GATE_TIERS` (T01), worded like its `timeout_seconds` check and
naming the gate, the value and the allowed set; every caller already turns that into a
CONFIGURATION ERROR. `PROMPT_PREAMBLE` (~line 6666) names `tier: close` beside `tier: broad` in the
"minus every gate declaring" and "Do NOT run" clauses, and the driver's close-suite run beside its
once-per-gate run. The fixtures of `tests/test_close_suite_oracle.py` (T01–T03) declare `tier: close` and must stay valid input
(`[FEAT-LOOP-2026-0203/G1-CLOSE]`).

**Acceptance criteria.**

1. Red first: `tests/test_gate_tier_values.py::GateTierValuesTest::test_unknown_tier_is_a_configuration_error`
   (new) fails on HEAD.
2. `GateTierValuesTest`: `order_gate_set` raises naming the gate and `narrow, broad, close` for
   `tier: closed` and for a non-string tier, and accepts `narrow`, `broad`, `close` and no key; the
   gate list of this repository's `.specfuse/verification.yml` and of
   `specfuse/loop/data/verification.yml.example` passes unchanged. `PreambleTest`:
   `PROMPT_PREAMBLE` contains `tier: close` in the sentence that forbids running `tier: broad`.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules, `tests/test_close_suite_oracle.py`
   included.

**Do not touch.** `resolve_gate_tiers` and the close-set code (T01); the reuse key (T02); the halt
(T03); the close's prompt section and `judge.py` (T04); docs, rules, skills and templates (T06).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a preamble test pins the exact preamble text and fails, update the pin
only for the `tier: close` words and declare it in `produces_amended:`. If any fixture under
`tests/` declares a tier value outside the allowed set, block naming it: the set is wrong or the
fixture is.
