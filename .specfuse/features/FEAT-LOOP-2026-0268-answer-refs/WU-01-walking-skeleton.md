---
id: FEAT-LOOP-2026-0268/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 7.00
effort: high
produces:
  - specfuse/loop/answer_refs.py
  - specfuse/loop/lint_plan.py
  - specfuse/loop/arm_eval.py
  - tests/test_answer_refs.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-27T02:46:07.812576+00:00
duration_seconds: 71.672
cost_usd: 0.391408
input_tokens: 32
output_tokens: 9796
---

# T01 — walking skeleton: a re-arm reason's `needs_human` reference is resolved and compared

**Objective.** Wire the thinnest path end to end:
- `specfuse lint` on an orchestrated feature (PLAN.md `feature_id` starting `INIT-`) reads each
  unit's `re_arm_history`;
- it resolves each entry's `answer_ref` with `specfuse pm answer show --ref <ref> --json
  --state-root $SPECFUSE_ORCH_STATE`;
- it reports an error when the entry's `reason` is not byte-equal to the answer's `answer.text`.

This creates `tests/test_answer_refs.py`, the gate's oracle, and makes it pass. Tracer bullet: the
other three fields (T02), the warnings and the unreachable-orchestrator path (T02), and standing
references (T03) may be absent. Stubs are permitted in this unit only.

**Context.**
- References: `FEAT-LOOP-2026-0268/T01`; `GATE-01.md` clauses 1 and 2; PLAN.md decisions 2, 3, 4
  and 6.
- New module `specfuse/loop/answer_refs.py`, holding the pattern from decision 2 and
  `lint_answer_refs(feature_dir) -> list[str]`, which returns errors and prints `WARN:` and note
  lines.
- `specfuse/loop/lint_plan.py`: call it from `lint(feature_dir)` and add its errors.
  `lint_ac_result_evidence` is the precedent for a lint that prints warnings.
- `specfuse/loop/arm_eval.py`: `tests/test_judge_path_registry.py` fails for any
  `specfuse/loop/*.py` that is in neither `JUDGE_MODULES` nor `NON_JUDGE_MODULES`. Add
  `answer_refs.py` to `JUDGE_MODULES`, next to `lint_plan.py`, with a one-line reason: it decides
  what the close's lint accepts.
- Frontmatter: `read_frontmatter`, whose parser is `_miniyaml`. It supports nested mappings inside
  lists, but has no block scalars and no inline `{}`.
- `answer show --json` returns `{kind, ref, initiative, id, what, answer: {text, at, via}}` for a
  `needs_human` reference. It exits 2 when the reference does not resolve.

**Acceptance criteria.**

1. Red first: `tests/test_answer_refs.py` (new) fails on HEAD. It writes a fake `specfuse`
   executable, a Python script, into a temporary directory and puts that directory first on `PATH`.
   The script answers `pm answer show --ref R --json --state-root S` from a JSON file named by an
   environment variable the test sets, and exits 2 for an unknown R.
2. `ScopeTest`: a `FEAT-…` feature with a re-arm entry whose `answer_ref` does not resolve produces
   no new error. The same entry in an `INIT-2026-0001/F01` feature is an error naming the unit file,
   `re_arm_history[0].answer_ref` and the reference.
3. `NeedsHumanTest`: a re-arm entry whose `reason` equals the fake's `answer.text` byte for byte
   passes. The same entry with one character changed is an error naming the field and the
   reference.
4. `python3 -m unittest tests.test_answer_refs tests.test_judge_path_registry -b` passes, and so
   does `tests.test_lint_plan` if present.

**Do not touch.** The driver's re-arm and judge code in `loop.py`; `unblock-wu` (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 4.

**Escalation triggers.** If `_miniyaml` cannot read a nested `re_arm_history` entry with a mapping
value, stop and say so. Do not add a parser.
