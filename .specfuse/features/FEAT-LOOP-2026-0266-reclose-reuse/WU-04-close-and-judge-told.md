---
id: FEAT-LOOP-2026-0266/T04
type: implementation
status: done
planned_cost_usd: 3.50
effort: high
produces_driver_helper:
  - format_verification_record_section
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/judge.py
  - tests/test_close_suite_told.py
runs_tests:
  - tests/test_close_profile_readers.py
  - tests/test_judge_module.py
  - tests/test_judge_close_path.py
  - tests/test_judge_driver_oracle.py
  - tests/test_judge_sees_dropped_produces.py
  - tests/test_caller_check_ratchet.py
  - tests/test_close_suite_oracle.py
model: sonnet
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T13:32:58.158573+00:00
attempts: 1
duration_seconds: 413.072
cost_usd: 0.585532
input_tokens: 48
output_tokens: 15852
---

# T04 — the close and the judge are told what the driver ran at this tree

**Objective.** The terminal close starts knowing which suites the driver already proved at the
current tree, and is told to cite them rather than re-run them; the judge reads the same facts and
keeps its right to reproduce.

**Context.** `FEAT-LOOP-2026-0266/T04`; `GATE-01.md` clause 6; PLAN.md decisions 4, 21, 22. In
`loop.py` add `format_verification_record_section(wu, feature_dir)`, appended by
`prepare_unit_dispatch` after `format_close_profile_section` (the pattern), for `wu.type == "close"`
only: `## Driver verification at this tree` with one line each for the broad run and the close
suite, read from the gate file's records against the current `_reuse_tree_key()` and gate-set
digest: fresh or reused (from the latest result or reuse event for the gate), `ran_at`, `ok`, gate
names (`resolve_gate_tiers` over the current `code` set), "does not cover this tree" on a key
mismatch, "none declared" with no `tier: close` gate; then the instruction not to re-run those
suites and to cite the record in `## Measurements`. In `judge.py` add an optional
`JudgeBundle.verification_runs` (default `None`), a `build_judge_bundle` keyword, and a
`## The driver's verification runs` section rendered only when set, beside the driver-oracle
section; no new numbered rule. `judge_close` passes it.

**Acceptance criteria.**

1. Red first: `tests/test_close_suite_told.py::ClosePromptSectionTest::test_terminal_close_prompt_names_both_records`
   (new) fails on HEAD.
2. `ClosePromptSectionTest`: after `prepare_unit_dispatch` (prep and oracles stubbed), a terminal
   close's body names both records, `reused` for a record whose latest event is a reuse, and the
   cite-not-re-run instruction, under `close_profile: full` and `close_profile: light`; a
   `close-intermediate` and an implementation unit get no such section. `JudgeBundleTest`: the
   rendered judge prompt carries the section when records are passed, and equals HEAD's render for
   the same bundle without them.
3. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `close_profile.py` and `closing_requirements.py` (decision 4: profiles
unaffected); the judge prompt's numbered rules; the reuse key (T02); `order_gate_set` (T05).

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a test pins a judge prompt rendered with no records and it changes, the
`None` path is not byte-identical: fix the render, never the test. If the section cannot tell fresh
from reused without a new record field, block naming it.
