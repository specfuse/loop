### T01#1

- **criterion:** Red first: `tests/test_rearm_oracle.py::RearmEndToEnd::test_blocked_unit_is_rearmed` (new) fails
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, specfuse/loop/arm_eval.py, tests/test_rearm_oracle.py

### T01#2

- **criterion:** That test runs `python3 -m specfuse.loop.rearm FEAT-2099-0001/T01 --reason "<text>"` on a
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, specfuse/loop/arm_eval.py, tests/test_rearm_oracle.py

### T01#3

- **criterion:** `RearmEndToEnd::test_second_rearm_appends` (the #3837 trap): re-arming a unit with
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, specfuse/loop/arm_eval.py, tests/test_rearm_oracle.py

### T01#4

- **criterion:** `RearmResolvesIds`: `T01 --feature FEAT-2099-0001` and an `INIT-2099-0001/F01/T01` id (folder
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, specfuse/loop/arm_eval.py, tests/test_rearm_oracle.py

### T02#1

- **criterion:** Red first: `tests/test_rearm_refusals.py::Refusals::test_empty_reason_is_refused` (new) fails
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_refusals.py, tests/test_rearm_oracle.py

### T02#2

- **criterion:** `Refusals`: an empty reason, a whitespace-only reason, a `type: human` unit (stderr names
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_refusals.py, tests/test_rearm_oracle.py

### T02#3

- **criterion:** `Spinning`: a spinning-escalated unit with neither flag is refused unchanged; with `--reproduced`
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_refusals.py, tests/test_rearm_oracle.py

### T02#4

- **criterion:** `DryRun`: `--dry-run` on a re-armable unit exits 0, prints `status`, `attempts`, `re_arm_count`
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_refusals.py, tests/test_rearm_oracle.py

### T03#1

- **criterion:** Red first: `tests/test_rearm_close_gate.py::CloseVerdict::test_done_close_loses_verdict` (new)
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_close_gate.py, tests/test_rearm_oracle.py

### T03#2

- **criterion:** `CloseVerdict`: a `done` close with `verdict: not_met` and a `blocked_human` `close-intermediate`
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_close_gate.py, tests/test_rearm_oracle.py

### T03#3

- **criterion:** `GateReopen`: an `awaiting_review` gate ends `open`; an `open` gate file is byte-identical
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_close_gate.py, tests/test_rearm_oracle.py

### T03#4

- **criterion:** `LintAfterRearm`: a clean fixture exits 0 with the resume command; a fixture with a lint error
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_close_gate.py, tests/test_rearm_oracle.py

### T04#1

- **criterion:** Red first: `tests/test_rearm_unsandboxed.py::Unsandboxed::test_rationale_has_two_homes` (new)
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_unsandboxed.py

### T04#2

- **criterion:** `Unsandboxed`: the re-armed unit has `unsandboxed: true`, and `unsandboxed_rationale` and the new
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_unsandboxed.py

### T04#3

- **criterion:** `MultilineReason`: a reason of three lines (one containing `: ` and one starting with `#`) reads
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_unsandboxed.py

### T04#4

- **criterion:** `OptionalFields`: `--answer-ref INIT-2099-0001#needs_human/x` writes `answer_ref`; a malformed
- **state:** `unverified`
- **covers:** specfuse/loop/rearm.py, tests/test_rearm_unsandboxed.py

### T05#1

- **criterion:** Red first: `tests/test_rearm_skill_docs.py::SkillCallsCommand::test_skill_runs_rearm` (new) fails
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, docs/skills.md, specfuse/loop/data/docs/skills.md, tests/test_rearm_skill_docs.py

### T05#2

- **criterion:** `SkillCallsCommand`: both skill copies are identical; each contains
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, docs/skills.md, specfuse/loop/data/docs/skills.md, tests/test_rearm_skill_docs.py

### T05#3

- **criterion:** `SkillKeepsRules`: the skill still contains "Per-WU decision required", "The evidence text is the
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, docs/skills.md, specfuse/loop/data/docs/skills.md, tests/test_rearm_skill_docs.py

### T05#4

- **criterion:** `DocsNameCommand`: `docs/methodology.md` and `docs/skills.md` contain
- **state:** `unverified`
- **covers:** plugins/specfuse/skills/unblock-wu/SKILL.md, .specfuse/skills/unblock-wu/SKILL.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, docs/skills.md, specfuse/loop/data/docs/skills.md, tests/test_rearm_skill_docs.py
