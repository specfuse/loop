### T01#1

- **criterion:** Red first: `tests/test_answer_refs.py` (new) fails on HEAD. It writes a fake `specfuse`
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#2

- **criterion:** `ScopeTest`: a `FEAT-…` feature with a re-arm entry whose `answer_ref` does not resolve produces
- **oracle:** python3 -m unittest -b tests.test_answer_refs.ScopeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#3

- **criterion:** `NeedsHumanTest`: a re-arm entry whose `reason` equals the fake's `answer.text` byte for byte
- **oracle:** python3 -m unittest -b tests.test_answer_refs.NeedsHumanTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T01#4

- **criterion:** `python3 -m unittest tests.test_answer_refs tests.test_judge_path_registry -b` passes, and so
- **oracle:** python3 -m unittest -b tests.test_answer_refs tests.test_judge_path_registry (tests.test_lint_plan is absent; the lint_plan modules also pass)
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, specfuse/loop/lint_plan.py, specfuse/loop/arm_eval.py, tests/test_answer_refs.py

### T02#1

- **criterion:** Red first: the new classes below fail before the change.
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#2

- **criterion:** `FieldsTest`: on an `INIT-` feature, each field with text and no reference prints exactly one
- **oracle:** python3 -m unittest -b tests.test_answer_refs.FieldsTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#3

- **criterion:** `MalformedTest`: a reference that does not match the decision-2 pattern is an error, including
- **oracle:** python3 -m unittest -b tests.test_answer_refs.MalformedTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#4

- **criterion:** `UnreachableTest`: each of these skips resolution with one note line naming the cause, and
- **oracle:** python3 -m unittest -b tests.test_answer_refs.UnreachableTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#5

- **criterion:** `PreviousScaffoldTest`: `lint()` on this repo's own `.specfuse/features/FEAT-LOOP-2026-0267-*`
- **oracle:** python3 -m unittest -b tests.test_answer_refs.PreviousScaffoldTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_answer_refs -b` passes.
- **oracle:** python3 -m unittest -b tests.test_answer_refs
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#1

- **criterion:** Red first: the new classes below fail before the change.
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#2

- **criterion:** `StandingPassTest`: a re-arm entry citing a standing reference passes when all of these hold:
- **oracle:** python3 -m unittest -b tests.test_answer_refs.StandingPassTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#3

- **criterion:** `StandingFailTest`: each of these alone is an error naming the condition:
- **oracle:** python3 -m unittest -b tests.test_answer_refs.StandingFailTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#4

- **criterion:** `StandingPlacementTest`: a standing reference in `judge_edit_acknowledged.answer_ref`, in a human
- **oracle:** python3 -m unittest -b tests.test_answer_refs.StandingPlacementTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_answer_refs -b` passes.
- **oracle:** python3 -m unittest -b tests.test_answer_refs
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** specfuse/loop/answer_refs.py, tests/test_answer_refs.py

### T04#1

- **criterion:** Red first: `tests/test_answer_refs_docs.py` (new) fails on HEAD.
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#2

- **criterion:** Both skill copies are identical. They name `failure_evidence` with `gate`, `command` and
- **oracle:** python3 -m unittest -b tests.test_answer_refs_docs.AnswerRefsDocs.test_skill_copies_identical tests.test_answer_refs_docs.AnswerRefsDocs.test_skill_names_fields
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#3

- **criterion:** `docs/methodology.md` and its packaged copy name:
- **oracle:** python3 -m unittest -b tests.test_answer_refs_docs.AnswerRefsDocs.test_docs_copies_identical tests.test_answer_refs_docs.AnswerRefsDocs.test_docs_name_contract
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py

### T04#4

- **criterion:** `python3 -m unittest tests.test_answer_refs_docs tests.test_answer_refs -b` passes, and so do the
- **oracle:** python3 -m unittest -b tests.test_answer_refs_docs tests.test_answer_refs tests.test_skills_vendored_in_sync tests.test_scaffold_data_in_sync
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `b4525d583580a033e720227552f43c5fe0072b93`
- **attempt:** `1`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_answer_refs_docs.py
