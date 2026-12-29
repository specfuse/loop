---
id: FEAT-LOOP-2026-0264/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
produces:
  - specfuse/loop/rearm.py
  - specfuse/loop/arm_eval.py
  - tests/test_rearm_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-28T22:28:25.646391+00:00
duration_seconds: 95.06
cost_usd: 0.387127
input_tokens: 32
output_tokens: 9046
---

# T01 — walking skeleton: `python3 -m specfuse.loop.rearm` re-arms a blocked unit in one write

**Objective.** Wire the thinnest path end to end: a new module `specfuse/loop/rearm.py` whose
`main()` resolves a work-unit id, re-arms a `blocked_human` implementation unit in one frontmatter
write, and prints the resume command. This makes the gate's oracle, `tests/test_rearm_oracle.py`,
exist and pass. Tracer bullet: refusals and dry run (T02), close/gate/lint (T03) and the
unsandboxed and optional fields (T04) may be absent; stubs are permitted in this unit only.

**Context.** `FEAT-LOOP-2026-0264/T01`; `GATE-01.md` clause 1 and clause 6's registry half;
PLAN.md decisions 1, 3, 9, 11 and assumptions A1, A4; issue #3837. Entry-point pattern:
`specfuse/loop/carry_attempt.py` (`argparse`, `prog="python3 -m specfuse.loop.carry_attempt"`,
`if __name__ == "__main__"`). Id resolution: copy what `show_narrow` does in `specfuse.loop.loop`
(`_feature_arg_for_wu_id`, `_resolve_feature_dir`, `find_feature`, `load_graph`, matching the full
id or its last segment); do not edit `specfuse.loop.loop`. Frontmatter: `read_frontmatter`, `FM`,
`_render_frontmatter_scalar`, `_int_or_zero`; build the new frontmatter in memory, matching only
top-level `^key:` lines as `write_frontmatter_field` does, append the new history entry after the
existing `re_arm_history` lines (create the key when absent), and write the file once. The entry
shape is the six fields in `plugins/specfuse/skills/unblock-wu/SKILL.md` §3 (`timestamp` ISO 8601
UTC; `prior_cost_usd` / `prior_duration_seconds` default `0.0`). Resume line:
`loop.resume_command_for(<feature_id>)`. Classify `rearm.py` in `JUDGE_MODULES` of
`specfuse/loop/arm_eval.py` with a one-line reason (decision 9). Test fixture: a temp dir holding
`.specfuse/features/FEAT-2099-0001-fixture/` (PLAN, GATE, one WU), as in
`tests/test_show_narrow_init_ids.py`; run the subprocess with `cwd` there and `PYTHONPATH` at this
repo's root.

**Acceptance criteria.**

1. Red first: `tests/test_rearm_oracle.py::RearmEndToEnd::test_blocked_unit_is_rearmed` (new) fails
   on HEAD and passes after this unit's edits.
2. That test runs `python3 -m specfuse.loop.rearm FEAT-2099-0001/T01 --reason "<text>"` on a
   `blocked_human` unit with `attempts: 3`, `cost_usd`, `duration_seconds` and no history, and
   asserts exit 0; `status: pending`; `attempts: 0`; `re_arm_count: 1`; one history entry whose six
   fields hold the prior values and the reason byte-equal; the body unchanged; the last stdout line
   equal to `resume_command_for`'s output.
3. `RearmEndToEnd::test_second_rearm_appends` (the #3837 trap): re-arming a unit with
   `re_arm_count: 1` and one entry holding `prior_status: done` and `reason: "status: done"` gives
   `re_arm_count: 2`, top-level `status: pending`, every existing history line byte-identical, and
   a second entry.
4. `RearmResolvesIds`: `T01 --feature FEAT-2099-0001` and an `INIT-2099-0001/F01/T01` id (folder
   `INIT-2099-0001-F01-x`) both resolve; an unknown id exits 1 and names it on stderr.

**Do not touch.** `specfuse.loop.loop`, `lint_plan.py`, `answer_refs.py`; both `unblock-wu`
skill copies and `docs/` (T05).

**Verification.** The narrow tier for `implementation`, plus
`python3 -m unittest tests.test_rearm_oracle tests.test_judge_path_registry -b`, plus
`python3 -c "from specfuse.loop.rearm import main"`.

**Escalation triggers.** If a helper named above cannot be reused without editing the driver
module, block and name it: editing `specfuse.loop.loop` widens the judge surface (PLAN.md
decision 10).
