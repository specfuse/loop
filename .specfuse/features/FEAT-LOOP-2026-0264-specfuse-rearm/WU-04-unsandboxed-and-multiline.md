---
id: FEAT-LOOP-2026-0264/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - specfuse/loop/rearm.py
  - tests/test_rearm_unsandboxed.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T02:29:17.971260+00:00
duration_seconds: 104.764
cost_usd: 0.376973
input_tokens: 28
output_tokens: 10291
---

# T04 — `--unsandboxed --rationale`, multi-line reasons, `answer_ref` and `failure_evidence`

**Objective.** The command covers the rest of what `/unblock-wu` writes today: the unsandboxed
re-arm, a reason that spans lines, the optional orchestrator reference and the copied failure
evidence.

**Context.** `FEAT-LOOP-2026-0264/T04`; `GATE-01.md` clause 4; PLAN.md decisions 1 and 5,
assumptions A2 and A5; extend `specfuse/loop/rearm.py`. Unsandboxed: the skill's "Re-arm UNSANDBOXED" step 4 (`unsandboxed: true`,
`unsandboxed_rationale`, history `reason` = the same string) and `load_wu`'s pairing check in
`specfuse.loop.loop`. `--unsandboxed` requires `--rationale` and refuses `--reason`;
`--rationale` without `--unsandboxed` is refused; an empty rationale is refused. Multi-line: write
the text as a `|-` block (`|+` when it ends in a newline), each line indented under the key, as
`_miniyaml` accepts since #3926 (`tests/test_frontmatter_multiline_evidence.py`); single-line text
keeps `_render_frontmatter_scalar`. `--answer-ref` must match `answer_refs.ANSWER_REF_RE`.
`failure_evidence`: when `answer_refs._last_attempt_before(feature_dir, wu_id, now)` has `outcome:
could_not_run`, copy its `gate`, `command`, `output` as a nested mapping exactly as the skill's
entry shows; otherwise omit it.

**Acceptance criteria.**

1. Red first: `tests/test_rearm_unsandboxed.py::Unsandboxed::test_rationale_has_two_homes` (new)
   fails on HEAD and passes after this unit's edits.
2. `Unsandboxed`: the re-armed unit has `unsandboxed: true`, and `unsandboxed_rationale` and the new
   entry's `reason` both byte-equal to the rationale; `loop.load_wu` loads it; `--unsandboxed`
   without `--rationale`, with `--reason`, or with a blank rationale, and `--rationale` alone, are
   each refused with files unchanged.
3. `MultilineReason`: a reason of three lines (one containing `: ` and one starting with `#`) reads
   back through `read_frontmatter` byte-equal, and `lint_plan.lint` on the fixture reports nothing.
4. `OptionalFields`: `--answer-ref INIT-2099-0001#needs_human/x` writes `answer_ref`; a malformed
   reference is refused; a fixture `events.jsonl` whose last `attempt_outcome` for the unit is
   `could_not_run` yields `failure_evidence` equal to that event's `gate`, `command`, `output`, and
   one whose last outcome is not gets none.

**Do not touch.** `specfuse.loop.loop`, `answer_refs.py`, `_miniyaml.py`, the T01–T03 test
modules, both skill copies and `docs/` (T05).

**Verification.** The narrow tier for `implementation`, plus
`python3 -m unittest tests.test_rearm_unsandboxed tests.test_rearm_close_gate tests.test_rearm_refusals tests.test_rearm_oracle tests.test_answer_refs -b`.

**Escalation triggers.** If a faithful multi-line or evidence value cannot round-trip through
`_miniyaml` without editing it, block naming the input: `_miniyaml.py` is a judge module.
