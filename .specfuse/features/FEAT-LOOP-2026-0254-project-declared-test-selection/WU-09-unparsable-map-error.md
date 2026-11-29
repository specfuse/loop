---
id: FEAT-LOOP-2026-0254/T09
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.75
produces:
  - specfuse/loop/loop.py
  - tests/test_declared_test_selection.py
produces_driver_helper:
  - verify
  - show_narrow
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-29T05:35:35.457010+00:00
duration_seconds: 93.998
cost_usd: 0.461556
input_tokens: 22
output_tokens: 7337
---

# T09 — a `verification.yml` the parser cannot read is a CONFIGURATION ERROR in `verify()` and `--show-narrow`

**Objective.** Discharge the last `FOLLOW-UPS.md` entry ("Definition of done 6: a path-keyed
`changed_path_map` mapping is not a CONFIGURATION ERROR", #3652's remaining sentence).

**Context.** `FEAT-LOOP-2026-0254/T09`; decision 2a in `PLAN.md`. On a real
`.specfuse/verification.yml` whose `changed_path_map` is the old path-keyed mapping
(`"docs/**": []`), `load_verification()` raises `_miniyaml.MiniYAMLError` before any shape
check runs. `run()` already refuses it up front (`.specfuse/verification.yml is malformed — …`),
but `verify()` and `show_narrow()` in `specfuse/loop/loop.py` let the bare exception escape, so
`specfuse run --show-narrow <WU-ID>` ends in a traceback. This unit edits `loop.py`; it does not
create it.

**Acceptance criteria.**

1. A new test class, `TestUnparsableMapIsAConfigError` in
   `tests/test_declared_test_selection.py`, writes a real `.specfuse/verification.yml` whose
   tests gate declares `narrow_selection.changed_path_map:` followed by `"docs/**": []`. It
   fails on HEAD (record the test name and the `MiniYAMLError` line in the RESULT's notes) and
   passes after:
   - `loop.verify()` returns `(False, report)` where `report` starts `CONFIGURATION ERROR`,
     names `.specfuse/verification.yml` and the parser's line number, and no gate runs (the
     stub runner records nothing);
   - `loop.show_narrow()` returns non-zero and prints the same message to stderr, with no
     traceback;
   - when the line the parser rejects sits under a `changed_path_map:` key, the message also
     shows the entry shape (`- paths: [...]` / `tests: [...]`).
2. A file the parser reads keeps today's behaviour: the existing `TestConfigErrors`,
   `TestShowNarrow` and `TestShippedExampleLoads` classes pass unchanged.
3. `git diff --exit-code HEAD -- specfuse/loop/_miniyaml.py` exits 0, and
   `python3 -m unittest tests.test_declared_test_selection tests.test_miniyaml_equivalence tests.test_miniyaml_negative tests.test_caller_check_ratchet -b` passes.

**Do not touch.** `specfuse/loop/_miniyaml.py`. `run()`'s up-front refusal. Selection rules
(T01–T07). Docs (T08).

**Verification.** The narrow tier for `implementation`, plus AC3's command.

**Escalation triggers.** If `verify()` is reached from a caller that relies on the
`MiniYAMLError` propagating (grep `except _miniyaml.MiniYAMLError` around its call sites),
block and name the caller.
