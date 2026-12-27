---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_answer_refs -v -b"
cost_budget_usd: 34.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:3d74d0118e306d9a8a4ff1a47e1fa7a9dd56ff69:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:467b3a82d371341622374a794661008fdb84eee5:4acc6dfc5e8cece358c167d876515eba4a39a500:60a7a2fc897abca1d5b21e307cd0941bfe2dd1fb:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:d447d121a08e664583201fc3a37eb93e332ea661:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f2871b3f22db08f64fa10951ba10a4e208cc654d:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-27T03:09:41.464607+00:00
  ok: true
  failing: []
---

# Gate 1 — human-only fields name the recorded answer, and the lint checks it

## Definition of done

Every clause has a test class in `tests/test_answer_refs.py` (clause 5: the modules named there).
The tests run `specfuse.loop.lint_plan.lint()` on fixture features. They resolve references through
a fake `specfuse` executable put first on `PATH`. The fake reads its answers from a JSON file the
test writes and exits 2 for an unknown reference. No test needs a real orchestrator.

1. **Scope.** The rule runs only when PLAN.md `feature_id` starts with `INIT-`. A `FEAT-…` feature
   with human-only fields and no `answer_ref` produces no new warning or error. A previous-scaffold
   feature, one with none of the new keys, lints exactly as before.
2. **The four fields.** On an orchestrated feature, each of these with text and no `answer_ref`
   gives one `WARN:` line naming the file and the field:
   - `re_arm_history[].reason`;
   - `judge_edit_acknowledged.reason`;
   - a `type: human` unit's `evidence`;
   - PLAN.md `judge_disabled_reason` when `judge_disabled: true`.

   With a `needs_human` reference whose `answer.text` equals the field byte for byte, the field
   passes. Each of these is an error naming the file, the field and the reference:
   - one changed character;
   - a reference that does not match the pattern;
   - a reference the command reports as unknown (exit 2).
3. **Unreachable orchestrator.** With `SPECFUSE_ORCH_STATE` unset, with no `specfuse` on `PATH`,
   or with the command failing with any exit other than 0 or 2, the resolution checks are skipped.
   One note line says why, and the lint does not fail because of it. A malformed reference is
   still an error.
4. **Standing references.** A `standing` reference in `re_arm_history[].answer_ref` passes only
   when all of these hold, taking T as the entry's `timestamp`:
   - its `scope` holds `re-arm-non-code-failure`;
   - `at <= T`;
   - it is not revoked, or `revoked_at > T`;
   - the unit's last `attempt_outcome` in `events.jsonl` before T is `could_not_run` with
     `failure_class` `sandbox` or `environment`;
   - `failure_evidence.command` and `failure_evidence.output` are non-empty.

   Breaking any one condition is an error that names it. A standing reference in any other
   human-only field is an error.
5. **Re-arm evidence and docs.** The `unblock-wu` skill (both copies) tells the re-arming session
   to copy `gate`, `command` and `output` from the unit's last `could_not_run` event into
   `failure_evidence`, and to record an `answer_ref` when the reply came from the orchestrator.
   `docs/methodology.md` (and its packaged copy) documents:
   - the four fields and `answer_ref`;
   - `judge_disabled_reason`;
   - `failure_evidence`;
   - the reference pattern;
   - the standing-reference conditions;
   - `SPECFUSE_ORCH_STATE`.

   A docs test pins these. `tests/test_judge_path_registry.py` passes with the new module
   classified.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap. The close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. The verdict
is still `not_met` for any of these:
- a probe or reading that shows the unmodified code contradicting a clause;
- a clause with no test class asserting it;
- a skipped test.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** No existing feature changes result: the rule
  is new, warning-only for a missing reference, and limited to `INIT-` features. This repo has no
  `INIT-` feature (clause 1).
- **Flag-scope table (§3).** `SPECFUSE_ORCH_STATE`: read by `answer_refs` only.
  `judge_disabled_reason` and `judge_disabled_answer_ref`: read by the lint only. The driver's
  `judge_disabled` behaviour is unchanged.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
