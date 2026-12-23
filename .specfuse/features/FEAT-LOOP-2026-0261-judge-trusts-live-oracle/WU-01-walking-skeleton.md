---
id: FEAT-LOOP-2026-0261/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
oracle_env: macos_local
produces_driver_helper:
  - judge_close
produces:
  - specfuse/loop/judge.py
  - specfuse/loop/loop.py
  - tests/test_judge_driver_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T14:26:18.434521+00:00
duration_seconds: 112.092
cost_usd: 0.299468
input_tokens: 22
output_tokens: 7034
---

# T01 — walking skeleton: a passing live oracle reaches the judge as evidence

**Objective.** Wire the thinnest path end to end: a gate declaring `oracle_env: macos_local`, a
close attempt whose `feature_oracle` passed, and the judge's prompt carrying that run with the
instruction to take it as evidence. This makes the gate's oracle,
`tests/test_judge_driver_oracle.py`, exist and pass. This is the tracer bullet: the tree-key
check and the negative cases may be stubbed as "always trusted when `oracle_env` is live and the
run passed" (T02 adds them), and the event fields may be absent (T03). Stubs are permitted in
this unit only.

**Context.** `FEAT-LOOP-2026-0261/T01`; `GATE-01.md` clause 1; PLAN.md decisions 1, 2 and 4;
issue #3768. Surfaces:
- `specfuse/loop/judge.py`: `JUDGE_UNREACHABLE_ORACLE_ENVS = frozenset({"macos_local",
  "linux_docker"})`; `DriverOracleRecord(command: str, exit_code: int, oracle_env: str,
  tree_key: str)`; `JudgeBundle` gains `driver_oracle: Optional[DriverOracleRecord] = None`;
  `build_judge_bundle(..., driver_oracle=None)` passes it through; `render_judge_prompt` adds,
  only when `driver_oracle` is set, a section `## The driver's own feature_oracle run` (command,
  exit code, environment, tree key) and a numbered rule in "Your job": this oracle needs an
  environment this session does not have, the driver ran it on exactly this tree and it passed,
  so take that run as the evidence for criteria resting on it, do not re-run it, and list those
  criteria on a `settled_by_driver_record:` line in the result block. With `driver_oracle` unset
  the rendered text must not change by a byte (clause 2 depends on it).
- `specfuse/loop/loop.py`: the close attempt's verification already runs the `feature_oracle`
  gate (look for `"name": "feature_oracle"`); keep its command and exit code where the close's
  `judge_close(...)` call can reach them, read the gate's `oracle_env` from `GATE-NN.md`
  frontmatter, and pass a `DriverOracleRecord` to `build_judge_bundle` when the env is in
  `JUDGE_UNREACHABLE_ORACLE_ENVS` and the run passed.

**Acceptance criteria.**

1. Red, then green: `tests/test_judge_driver_oracle.py` (new; classes `RecordInPromptTest`,
   `NoRecordPromptUnchangedTest`, `JudgeCloseCarriesRecordTest`) fails on HEAD before the code and
   passes after it, together with `tests.test_judge_module`, `tests.test_judge_close_path` and
   `tests.test_judge_sees_dropped_produces`.
2. `RecordInPromptTest` and `NoRecordPromptUnchangedTest` (clauses 1, 2): a bundle with a record
   renders the command, `exit 0`, `macos_local`, the tree key, the take-as-evidence rule and
   `settled_by_driver_record:`; a bundle without one renders exactly what HEAD's
   `render_judge_prompt` renders for the same fields (compare against a copy of HEAD's output
   captured in the test as a fixture string built from the same bundle).
3. `JudgeCloseCarriesRecordTest` (clause 1): `judge_close` on a fixture feature whose gate says
   `oracle_env: macos_local`, given a passing oracle record, sends the stub judge a prompt
   containing the record.

**Do not touch.** `lint_plan.py`, templates and docs (T04); the `judged` payload (T03); the
verdict rules in `judge_close`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If the close attempt's `feature_oracle` result is not reachable from the
`judge_close` call site without restructuring the attempt loop, pass it through the smallest
existing carrier (the attempt's gate results) and say which in the RESULT; if that needs more
than one new parameter on `judge_close`, block and describe the shape.
