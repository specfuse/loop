<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0264

Four items. The unmodified code behaves as each clause says, so under `GATE-01.md` none makes the
verdict `not_met`; each is recorded so a fix, a test or a wording change can close it.

### `finalize_fix_unit_insertion` re-renders `re_arm_history` and keeps only each entry's `reason` (PLAN.md decision 8)

**Tracked as #3941.**

**Criterion (verbatim).** "Also untouched: `finalize_fix_unit_insertion` (loop.py), which re-renders
`re_arm_history` keeping only each entry's `reason`, so a fix-unit insertion drops earlier entries'
other fields. That is a separate bug, noted here for a follow-up issue." (`PLAN.md` decision 8, out
of scope for this feature.)

**Evidence.** `finalize_fix_unit_insertion` is defined at `specfuse/loop/loop.py:2199`; this feature
did not change it. The history entries `specfuse.loop.rearm` writes (`timestamp`, `prior_status`,
`prior_attempts`, `prior_cost_usd`, `prior_duration_seconds`, `reason`, and the optional `answer_ref`
and `failure_evidence`) are the fields it would drop. No test in this feature drives a fix-unit
insertion over a re-armed unit.

**Re-run condition.** A test that inserts a fix unit after a unit with a command-written
`re_arm_history` of two entries and asserts every field of both entries survives; the fix to that
re-render.

### A re-arm's "written once" and "every other frontmatter line unchanged" are not asserted (clause 1)

**Tracked as #3942.**

**Criterion (verbatim).** "the file is written once; the body and every other frontmatter line are
unchanged".

**Evidence.** Two mutation probes in a copy of the tree survived the four rearm test modules (all
`OK`): dropping another top-level frontmatter line (`duration_seconds`) from the unit, and calling
`write_text` twice in `rearm`. The unmodified code is correct: `_plan` carries every line of the
block it does not set, and `rearm` writes once. `RearmEndToEnd.test_blocked_unit_is_rearmed` asserts
the body and the changed keys, and `test_second_rearm_appends` the existing history lines, but no
test compares the remaining frontmatter lines or counts writes.

**Re-run condition.** A test that gives the unit extra top-level keys (`depends_on`, `model`, a
`produces:` list) and asserts those lines are byte-identical after the re-arm, and one that
patches `Path.write_text` and asserts one call on the unit file.

### "Prints why" is asserted for only some refusals (clause 2)

**Tracked as #3943.**

**Criterion (verbatim).** "Each of these exits non-zero, prints why, and leaves every file
byte-identical: an empty or whitespace-only reason; ..."

**Evidence.** `Refusals.test_empty_reason_is_refused` and `test_whitespace_reason_is_refused` pass no
`expect`, so they assert the exit code and the unchanged files but not the message; the same holds for
`Spinning.test_neither_flag_refused`, which asserts exit 2. The code does print one: `refusal` returns
"refused: --reason must be a non-empty rationale" and the spinning line names the signature and both
flags (read at `specfuse/loop/rearm.py`, `refusal`). Message wording could change to an empty string
with no test failing.

**Re-run condition.** `expect=` on those three tests naming `--reason`, `--reproduced` and
`--override` respectively.

### The skill says the command "refuses a unit that is not `blocked_human`", which the command does not (clause 5)

**Tracked as #3944.**

**Criterion (verbatim).** "Both `/unblock-wu` copies are identical, run `python3 -m specfuse.loop.rearm`
for `r`, `w` and `u`, keep the per-unit propose-and-confirm, the rule that the reason is the operator's
own words and the `--done --evidence` section, and no longer list the frontmatter edits to make by
hand."

**Evidence.** `plugins/specfuse/skills/unblock-wu/SKILL.md:169` (and the identical `.specfuse/skills`
copy) says the command "refuses a unit that is not `blocked_human`". The command re-arms a `done`
`close` or `close-intermediate` (PLAN.md A3; `Refusals.test_done_implementation_is_refused` and
`CloseVerdict.test_done_close_loses_verdict`). The clause as written holds, so this is not a
contradiction of it; the sentence misdescribes the command to an operator reading the skill, and no
test reads it.

**Re-run condition.** The sentence names the re-armable set (`blocked_human`; `done` for a close),
in both skill copies, with a `SkillCallsCommand` assertion on the new wording.
