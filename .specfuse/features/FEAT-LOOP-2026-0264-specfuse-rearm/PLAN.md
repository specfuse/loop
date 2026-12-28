---
feature_id: FEAT-LOOP-2026-0264
title: "`specfuse rearm`: one tested command applies every re-arm rule, and `/unblock-wu` calls it"
slug: specfuse-rearm
branch: feat/FEAT-LOOP-2026-0264-specfuse-rearm
roadmap_goal: Re-arming a work unit is one command that refuses what the re-arm rules refuse and writes status, attempts, the re-arm count and history, a close's verdict and the gate's status correctly every time, with the operator's reason recorded verbatim, and `/unblock-wu` calls it instead of describing a hand edit.
autonomy_default: auto
status: active
github_issue: 3837
planned_cost_usd: 20.00
---

# Plan: `specfuse rearm`

Re-arming a work unit is a hand edit of frontmatter guided by `/unblock-wu`'s prose (#3837). Each
step is a chance to get it wrong: on a consumer (2026-12-25) a hand re-arm kept a judge-lowered
`verdict: not_met` and cost an hour and a third close, and a second hand edit matched `status: done`
inside `re_arm_history` (`prior_status: done`) and was stopped only by an assertion. This feature
moves the rules into one tested command and makes the skill call it.

## Decisions (2026-12-28)

The operator supplied decisions 1–8 (answers-supplied drafting). Where the code contradicted one,
the drafter's resolution is recorded as an **Assumption** under it; decisions 9–11 are the
drafter's recommendations, also assumptions.

1. **Command.** `rearm <WU-ID> --reason "<operator's words>"`, resolving the id as
   `specfuse run --show-narrow` does (`--feature`, `INIT-` ids). The reason is recorded verbatim,
   never drafted or altered; an empty or whitespace-only reason is refused. A multi-line reason is
   stored as a literal block scalar, which `_miniyaml` accepts since #3926.
   - **Assumption A1 (code contradicts "`specfuse rearm`").** `specfuse <subcommand>` is dispatched
     by the umbrella package's `DELEGATED_COMMANDS` table (`specfuse/cli.py` in the separate
     `specfuse` repo), not by anything in this repo. This feature ships the module
     `specfuse/loop/rearm.py`, run as `python3 -m specfuse.loop.rearm`, the precedent of
     FEAT-2026-0224 (`python3 -m specfuse.loop.layout`, "the `specfuse layout` command comes with
     the umbrella's dispatch entry, after the release that contains this module"). The umbrella
     entry `"rearm": ("specfuse.loop.rearm:main", None, …)` is a post-merge item. No
     `specfuse-rearm` console script: the umbrella's rule is that a new tool gets no flat alias.
   - **Assumption A2 (`|` vs exact round trip).** A `|` block reads back with a trailing newline the
     operator did not type. A multi-line reason is written as `|-` (strip chomping, also accepted
     since #3926) so `read_frontmatter` returns the operator's text exactly; a reason that itself
     ends in a newline is written `|+`. Test: the round trip is byte-equal.
2. **Refusals** (exit non-zero, nothing written): empty reason; a `type: human` unit (pointing at
   `/unblock-wu <WU-ID> --done --evidence`); a unit not in a re-armable status (the message lists
   the re-armable statuses); a spinning-escalated unit (`escalation_reason:
   spinning_signature_repeat`) without `--reproduced` or `--override`.
   - **Assumption A3 (code contradicts "re-armable statuses from the skill").** The skill names only
     `blocked_human`. The repo's own history disagrees: of 56 `re_arm_history` entries in
     `.specfuse/features/*/WU-*.md`, 23 have `prior_status: done`, 22 of them on `close` units (a
     terminal close that recorded or was judge-lowered to `not_met` stays `done`; #3837's own case).
     Refusing them would leave the case this feature exists for as a hand edit. Re-armable:
     `blocked_human` for every non-`human` type, and `done` for `close` / `close-intermediate`.
     Everything else (`pending`, `draft`, `in_progress`, `waiting`, `abandoned`, a `done`
     implementation unit) is refused. Narrowing to `blocked_human` only is a one-line change in T02
     if the reviewer prefers the skill's wording.
   - `--reproduced` writes `reproduced_signature` equal to the unit's `escalation_failure_signature`
     (what `rearm_reproduction_gate` compares); `--override` writes `re_arm_override: true`. They
     are mutually exclusive, and either one on a unit that is not spinning-escalated is refused
     (drafter's choice: writing an attestation for an escalation that never happened is noise).
3. **One frontmatter write per file.** Status → `pending`, `attempts: 0`, `re_arm_count` + 1, one
   appended `re_arm_history` entry with the six fields the skill defines (`timestamp`,
   `prior_status`, `prior_attempts`, `prior_cost_usd`, `prior_duration_seconds`, `reason`). For
   `close` / `close-intermediate` the `verdict:` key is removed in the same write. Existing history
   lines are kept byte for byte; only top-level keys are matched (the `prior_status: done` trap).
   - **Assumption A4 (code: no one-write helper).** `write_frontmatter_field` and
     `write_frontmatter_block` each rewrite the whole file, so composing them is several writes. The
     command builds the new frontmatter in memory with the same top-level matching (`^key:`) and
     `_render_frontmatter_scalar`, and writes the file once. `loop.py`'s writers are not changed.
   - **Assumption A5 (code: two optional history fields).** The skill also writes an optional
     `answer_ref` (FEAT-LOOP-2026-0268) and copies `failure_evidence` from the unit's last
     `could_not_run` `attempt_outcome`. Since the skill now calls the command (decision 6), the
     command carries both, or the standing-reference lint loses its evidence: `--answer-ref` is
     validated with `answer_refs.ANSWER_REF_RE`, and `failure_evidence` is copied, never authored,
     using `answer_refs._last_attempt_before`.
4. **Gate, lint, resume.** A gate at `awaiting_review` is set to `open` (a second file's single
   write). Then the feature lint runs (`lint_plan.lint`) and the resume command
   (`loop.resume_command_for`) is printed. `--dry-run` prints the planned changes and writes
   nothing. Drafter's choice: when the lint reports errors the re-arm stays written, the errors are
   printed, the resume command is withheld and the exit code is 1.
5. **`--unsandboxed --rationale "<operator's words>"`** is a re-arm variant of this command: it adds
   `unsandboxed: true` and `unsandboxed_rationale` (verbatim) to the same write, and the history
   entry's `reason` is the same string, as the skill records today ("one input, two homes"). So
   `--unsandboxed` takes `--rationale` instead of `--reason` (both, or either flag alone, is
   refused). The security confirmation and the LEARNINGS note stay in the skill. The `type: human`
   `--done --evidence` path stays in the skill, not in this command.
6. **`/unblock-wu`** (both copies) calls the command instead of describing the frontmatter edit,
   keeps its propose-and-confirm and its rule that the reason is the operator's own words, and keeps
   the `--done --evidence` section. The `w` choice still runs `carry_attempt` first and passes its
   reason with the ` (carried <saved_ref>)` suffix the skill writes today.
7. **Additive only.** No event or frontmatter schema change; existing re-armed units still lint.
8. **Out of scope:** `--all`, `waits:` units, and the driver's own re-arm fold. Also untouched:
   `finalize_fix_unit_insertion` (loop.py), which re-renders `re_arm_history` keeping only each
   entry's `reason`, so a fix-unit insertion drops earlier entries' other fields. That is a separate
   bug, noted here for a follow-up issue.
9. **Module classification (assumption).** `rearm.py` goes in `arm_eval.JUDGE_MODULES`: it writes
   `re_arm_history[].prior_attempts`, which `fold_cumulative_on_rearm` sums into
   `cumulative_attempts`, and removes a close's `verdict`. `tests/test_judge_path_registry.py`
   requires every module to be classified.
10. **Autonomy `auto` (assumption).** The judge gives the verdict. `arm_eval.py` is a judge module,
    so the terminal judge-editing stop halts before the close and needs the operator's
    `judge_edit_acknowledged` and a re-arm.
11. **Oracle shape (assumption).** `tests/test_rearm_oracle.py` holds only T01's end-to-end case, so
    the oracle can pass after the first unit (#3839's lesson); every later clause has its own test
    module.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rln "re_arm\|rearm\|prior_status\|def write_frontmatter_field\|def write_frontmatter_block\|unblock" specfuse/loop/*.py`
  and `grep -rn "def .*unblock\|def .*rearm\|def .*re_arm" specfuse/`.
- **Verdict:** no operator-side re-arm writer exists. The driver reads re-arms
  (`detect_rearm_dispatch`, `rearm_reproduction_gate`, `fold_cumulative_on_rearm`, which also clears
  a re-armed close's `verdict` at dispatch, #3826) and `rearm_migration.py` stamps old units; none
  writes an operator re-arm. Building new, reusing: `_feature_arg_for_wu_id`,
  `_resolve_feature_dir`, `find_feature`, `load_graph`, `read_frontmatter`, `FM`,
  `_render_frontmatter_scalar`, `_int_or_zero`, `resume_command_for` (loop.py); `lint_plan.lint`;
  `answer_refs.ANSWER_REF_RE` and `_last_attempt_before`; `_miniyaml`'s block scalars (#3926).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0264/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0264/T02
        file: WU-02-refusals-and-dry-run.md
        depends_on: [FEAT-LOOP-2026-0264/T01]
      - id: FEAT-LOOP-2026-0264/T03
        file: WU-03-close-gate-and-lint.md
        depends_on: [FEAT-LOOP-2026-0264/T02]
      - id: FEAT-LOOP-2026-0264/T04
        file: WU-04-unsandboxed-and-multiline.md
        depends_on: [FEAT-LOOP-2026-0264/T03]
      - id: FEAT-LOOP-2026-0264/T05
        file: WU-05-skill-and-docs.md
        depends_on: [FEAT-LOOP-2026-0264/T04]
      - id: FEAT-LOOP-2026-0264/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0264/T05]
```

## Post-merge checklist

- In the `specfuse` umbrella repo, add `"rearm": ("specfuse.loop.rearm:main", None, "re-arm a
  blocked work unit")` to `DELEGATED_COMMANDS` after the loop release carrying this module, so
  `specfuse rearm` works (Assumption A1).
- The next real halt in this repo or a consumer is re-armed with `/unblock-wu` through the command,
  and the following `specfuse run` dispatches it with a `re_arm_dispatched` event carrying the
  operator's reason.

## Notes

- Ceremony: five implementation units, one gate, one terminal `close`.
- T01–T04 all edit `specfuse/loop/rearm.py`, so they run in sequence; T05 edits only the skill and
  docs.
- The `prior_status: done` trap test sits in T01, not T03 as first sketched: T01 builds the single
  write, so the trap is that unit's property to prove.
