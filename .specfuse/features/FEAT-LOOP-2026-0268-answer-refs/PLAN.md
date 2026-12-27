---
feature_id: FEAT-LOOP-2026-0268
title: Trace human-only loop fields to the orchestrator's recorded answer
slug: answer-refs
branch: feat/FEAT-LOOP-2026-0268-answer-refs
roadmap_goal: In an orchestrated feature, every field that must hold a person's own words can name the orchestrator's recorded answer it came from, and `specfuse lint` checks that the reference resolves, that the text is the person's text, and that a standing authorization is used only to re-arm after a failure that was not the code's fault.
autonomy_default: auto
status: active
github_issue: 3869
planned_cost_usd: 28.00
---

# Plan: answer references

Some loop fields must hold the human's own words: a re-arm reason, the reason a judge-edit stop
was acknowledged, the evidence of a `type: human` step, and the reason a feature runs without a
judge. In orchestrated runs the PM copies the person's reply into those fields by hand, and nothing
ties the field to what the person said (#3869). specfuse-orchestrator keeps each answer verbatim and
gives it a stable reference (`<INIT>#needs_human/<id>`, `<INIT>#standing/<id>`) that
`specfuse pm answer show --ref <ref> --json` resolves (specfuse/orchestrator#212, #222). This
feature adds an optional `answer_ref` next to each human-only field and a lint rule that checks it.
The "not the code's fault" test uses the `could_not_run` outcome and its `sandbox` and
`environment` classes from FEAT-LOOP-2026-0267 (#3870).

## Decisions (2026-12-26)

The issue and the orchestrator's comment answered the elicitation questions. The names in
decisions 2 and 5 were posted on #3869. The rest are the drafter's recommendations, recorded here
as assumptions.

1. **Which fields are human-only.** Four, each gaining an optional sibling `answer_ref`:
   - a unit's `re_arm_history[].reason`, with `re_arm_history[].answer_ref`;
   - a unit's `judge_edit_acknowledged.reason` (the loop's waiver), with
     `judge_edit_acknowledged.answer_ref`;
   - a `type: human` unit's `evidence`, with `answer_ref`;
   - PLAN.md's reason for `judge_disabled: true`. No field holds it today, so this feature adds
     `judge_disabled_reason` with `judge_disabled_answer_ref`, both optional.
2. **The reference.** It matches
   `^(INIT-\d{4}-\d{4})#(needs_human|standing)/([a-z0-9][a-z0-9-]{0,63})$`. A `needs_human`
   reference is accepted in every human-only field. A `standing` reference is accepted only in
   `re_arm_history[].answer_ref`, and only when all of these hold, with T the re-arm entry's
   `timestamp`:
   - `re-arm-non-code-failure` is in its `scope`;
   - `at <= T`, and it is not revoked or was revoked after T;
   - the attempt the re-arm follows has `outcome: could_not_run` and `failure_class` `sandbox` or
     `environment`;
   - the entry's `failure_evidence` has a non-empty `command` and `output`.
3. **Who the rule applies to.** Only orchestrated features: PLAN.md `feature_id` starting `INIT-`.
   Standalone features are exempt, so a consumer on the previous scaffold lints exactly as before.
4. **Severities.** A human-only field with no `answer_ref` is a warning. Errors:
   - a malformed reference;
   - a reference that does not resolve (exit 2);
   - a `needs_human` reference whose field text is not byte-equal to `answer.text`;
   - a `standing` reference outside `re_arm_history`, or one that fails a condition in decision 2.

   Hardening the missing-reference warning into an error is left for when the rule is adopted, as
   the issue proposes.
5. **Evidence field.** `re_arm_history[].failure_evidence: {gate, command, output}`, single-line
   double-quoted strings. `unblock-wu` copies it from the unit's last `could_not_run` event when it
   re-arms that unit.
6. **Resolving.** The lint runs `specfuse pm answer show --ref <ref> --json --state-root
   <$SPECFUSE_ORCH_STATE>`. When `SPECFUSE_ORCH_STATE` is unset, the `specfuse` command is missing,
   or the command fails other than with exit 2, the resolution checks are skipped with one note
   line. The pattern and placement checks still run. A configured path, other than the
   environment variable, is out of scope.
7. **Out of scope:**
   - making `answer_ref` required;
   - the PM writing the references, which is the orchestrator's side;
   - comparing a standing reference's text with the field.

   The orchestrator's rule for standing references sets no text equality.
8. **Autonomy `auto`.** `lint_plan.py` and `arm_eval.py` are judge modules. The terminal
   judge-editing stop will halt before the close and needs the operator's
   `judge_edit_acknowledged`.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "answer_ref\|SPECFUSE_ORCH_STATE\|specfuse pm\|judge_disabled_reason\|failure_evidence" specfuse .specfuse`.
- **Verdict:** none exists. Reused:
  - the WARN-print lints in `lint_plan.py` (`lint_ac_result_evidence`) for the warning shape;
  - `read_frontmatter` and `_miniyaml` for the fields;
  - `events.jsonl` `attempt_outcome` records for the prior attempt's outcome and class;
  - the `could_not_run` event's `gate`, `command` and `output` for the evidence the re-arm copies.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0268/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0268/T02
        file: WU-02-every-field.md
        depends_on: [FEAT-LOOP-2026-0268/T01]
      - id: FEAT-LOOP-2026-0268/T03
        file: WU-03-standing-references.md
        depends_on: [FEAT-LOOP-2026-0268/T02]
      - id: FEAT-LOOP-2026-0268/T04
        file: WU-04-unblock-and-docs.md
        depends_on: [FEAT-LOOP-2026-0268/T03]
      - id: FEAT-LOOP-2026-0268/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0268/T04]
```

## Post-merge checklist

- In an orchestrated feature whose PM recorded a `needs_human` answer with the orchestrator release
  carrying specfuse/orchestrator#222, `specfuse lint` with `SPECFUSE_ORCH_STATE` set resolves a
  re-arm's `answer_ref` against the real `specfuse pm answer show` and passes. Editing one character
  of the reason then fails the lint.

## Notes

- Ceremony: four implementation units, one gate, one terminal `close`.
- The units share `specfuse/loop/answer_refs.py` and its tests, so they run in sequence.
