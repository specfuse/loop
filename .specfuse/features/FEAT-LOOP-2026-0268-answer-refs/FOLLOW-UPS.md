<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0268

Five proof gaps. The unmodified code behaves as each clause says, so under `GATE-01.md` none makes
the verdict `not_met`; each is recorded so a test can close it. Every row below is a substitution in
a copy of the tree under which `tests.test_answer_refs` and `tests.test_answer_refs_docs` stayed
green (see `RETROSPECTIVE.md` "Mutation probe").

### The reference pattern's bounds are not tested (clause 2)

**Tracked as #3891.**

**Criterion (verbatim).** "a reference that does not match the pattern" is an error naming the file,
the field and the reference.

**Evidence.** Raising the slug length from `{0,63}` to `{0,200}`, and widening `INIT-\d{4}-\d{4}` to
`\d{4,5}`, each left both modules green. The only malformed reference any test uses is
`INIT-2026-0001#needs_human/Bad Slug` (a space and capitals).

**Re-run condition.** A test with a 65-character slug, a five-digit year or sequence, a slug that
starts with `-`, and an unknown kind (`INIT-2026-0001#other/x`), each an error naming the field.

### "Byte for byte" is not distinguished from "equal after trimming" (clause 2)

**Tracked as #3892.**

**Criterion (verbatim).** "With a `needs_human` reference whose `answer.text` equals the field byte
for byte, the field passes."

**Evidence.** Replacing `text != answer_text` with a comparison of the stripped strings left both
modules green. Every changed-text test changes one letter inside the sentence.

**Re-run condition.** A test where the field is the answer's text plus a trailing newline or space
(and one with a leading space), asserting an error naming the field and the reference.

### Which fields are selected is pinned by one case each (clause 2)

**Tracked as #3893.**

**Criterion (verbatim).** "each of these with text and no `answer_ref` gives one `WARN:` line
naming the file and the field: ... PLAN.md `judge_disabled_reason` when `judge_disabled: true`."

**Evidence.** Three substitutions left both modules green: reading `judge_disabled_reason` when
`judge_disabled` is false or absent; warning for a field with empty or whitespace-only text; reading
`evidence` on a unit that is not `type: human`. No fixture has `judge_disabled: false` with a reason,
an empty field, or a non-human unit with `evidence`.

**Re-run condition.** Three negative cases on an `INIT-` feature, each asserting no `WARN:` line:
`judge_disabled: false` with a `judge_disabled_reason`; a re-arm entry with `reason: ""`; an
implementation unit with an `evidence` key.

### Three standing-reference boundaries are not tested (clause 4)

**Tracked as #3894.**

**Criterion (verbatim).** "it is not revoked, or `revoked_at > T`"; "the unit's last
`attempt_outcome` in `events.jsonl` before T is `could_not_run` with `failure_class` `sandbox` or
`environment`"; "`failure_evidence.command` and `failure_evidence.output` are non-empty."

**Evidence.** Each of these left both modules green: `revoked_at <= T` changed to `revoked_at < T`
(a revocation at exactly T passes, the clause says it fails); an attempt timestamped exactly T
counted as "before T"; a whitespace-only `command` or `output` accepted as non-empty. Removing the
`outcome != could_not_run` branch also left them green, because the `failed` / `tests` case still
errors through the class branch and its message contains `could_not_run`, so no test sees which
condition is named. `test_revoked_before_entry` uses one second before T; `test_at_equal_to_entry_time_passes`
covers `at == T` only.

**Re-run condition.** Tests for `revoked_at == T` (an error), an `attempt_outcome` at exactly T (not
counted), `command: "   "` and `output: "   "` (each an error naming the key), and a `failed` prior
attempt whose error says the outcome, not the class, is wrong.

### The skill test does not pin the instruction to copy from the last `could_not_run` event (clause 5)

**Tracked as #3895.**

**Criterion (verbatim).** "The `unblock-wu` skill (both copies) tells the re-arming session to copy
`gate`, `command` and `output` from the unit's last `could_not_run` event into `failure_evidence`,
and to record an `answer_ref` when the reply came from the orchestrator."

**Evidence.** `test_skill_names_fields` asserts the words `failure_evidence`, `answer_ref`, `gate`,
`command`, `output` and `could_not_run` appear in the skill, and the verbatim-evidence sentence.
Replacing "`failure_evidence` is copied, not authored" with "`failure_evidence` is written" in both
copies left it green. `gate`, `command` and `output` also appear in the skill's YAML example, so the
terms alone cannot show the instruction survived.

**Re-run condition.** An assertion on the copy sentence itself (for example, that the skill contains
"copy that event's `gate`, `command` and `output`" and "when the operator names the orchestrator
reference").
