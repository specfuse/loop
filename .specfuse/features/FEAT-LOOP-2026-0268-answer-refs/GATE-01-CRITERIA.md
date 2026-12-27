### T01#1

- **criterion:** Red first: `tests/test_answer_refs.py` (new) fails on HEAD. It writes a fake `specfuse`
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#2

- **criterion:** `ScopeTest`: a `FEAT-…` feature with a re-arm entry whose `answer_ref` does not resolve produces
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#3

- **criterion:** `NeedsHumanTest`: a re-arm entry whose `reason` equals the fake's `answer.text` byte for byte
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#4

- **criterion:** `python3 -m unittest tests.test_answer_refs tests.test_judge_path_registry -b` passes, and so
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T02#1

- **criterion:** Red first: the new classes below fail before the change.
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#2

- **criterion:** `FieldsTest`: on an `INIT-` feature, each field with text and no reference prints exactly one
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#3

- **criterion:** `MalformedTest`: a reference that does not match the decision-2 pattern is an error, including
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#4

- **criterion:** `UnreachableTest`: each of these skips resolution with one note line naming the cause, and
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#5

- **criterion:** `PreviousScaffoldTest`: `lint()` on this repo's own `.specfuse/features/FEAT-LOOP-2026-0267-*`
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_answer_refs -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#1

- **criterion:** Red first: the new classes below fail before the change.
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#2

- **criterion:** `StandingPassTest`: a re-arm entry citing a standing reference passes when all of these hold:
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#3

- **criterion:** `StandingFailTest`: each of these alone is an error naming the condition:
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#4

- **criterion:** `StandingPlacementTest`: a standing reference in `judge_edit_acknowledged.answer_ref`, in a human
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_answer_refs -b` passes.
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T04#1

- **criterion:** Red first: `tests/test_answer_refs_docs.py` (new) fails on HEAD.
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#2

- **criterion:** Both skill copies are identical. They name `failure_evidence` with `gate`, `command` and
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#3

- **criterion:** `docs/methodology.md` and its packaged copy name:
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#4

- **criterion:** `python3 -m unittest tests.test_answer_refs_docs tests.test_answer_refs -b` passes, and so do the
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py
