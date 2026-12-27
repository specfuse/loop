---
id: FEAT-LOOP-2026-0268/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/answer_refs.py
  - tests/test_answer_refs.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-27T02:48:46.325410+00:00
duration_seconds: 115.088
cost_usd: 0.400724
input_tokens: 26
output_tokens: 12828
---

# T03 — a standing reference re-arms only after a failure that was not the code's fault

**Objective.** Accept a `standing` reference only in `re_arm_history[].answer_ref`, and only when
the authorization covers the re-arm, was in force at the re-arm's time, and the attempt it follows
was `could_not_run` with recorded evidence.

**Context.**
- The code lives in `specfuse/loop/answer_refs.py` (from T01).
- References: `FEAT-LOOP-2026-0268/T03`; `GATE-01.md` clause 4; PLAN.md decisions 2 and 5.
- `answer show --json` for a standing reference returns
  `{kind, ref, initiative, id, text, at, via, scope, revoked, revoked_at, revoked_text}`. A
  revoked authorization still resolves, so check the dates, not the exit code.
- T is the re-arm entry's `timestamp`, an ISO-8601 string. Compare as timezone-aware datetimes.
- The attempt the re-arm follows is the unit's last `attempt_outcome` event in the feature's
  `events.jsonl` with a timestamp before T, matched on `correlation_id`. The outcome and the class
  are those FEAT-LOOP-2026-0267 emits: `outcome: could_not_run`, `failure_class` `sandbox` or
  `environment`.
- The evidence is `failure_evidence: {gate, command, output}` on the entry.

**Acceptance criteria.**

1. Red first: the new classes below fail before the change.
2. `StandingPassTest`: a re-arm entry citing a standing reference passes when all of these hold:
   - scope `[re-arm-non-code-failure]`;
   - `at` before T and not revoked;
   - the prior attempt is `could_not_run`/`sandbox`;
   - `failure_evidence.command` and `.output` are non-empty.
3. `StandingFailTest`: each of these alone is an error naming the condition:
   - the scope is missing;
   - `at` is after T;
   - revoked with `revoked_at` before T;
   - the prior attempt is `failed`/`tests`;
   - the prior attempt has a null class;
   - no prior attempt;
   - `command` is empty;
   - `output` is missing.

   `revoked_at` after T passes.
4. `StandingPlacementTest`: a standing reference in `judge_edit_acknowledged.answer_ref`, in a human
   unit's `answer_ref`, or in `judge_disabled_answer_ref` is an error.
5. `python3 -m unittest tests.test_answer_refs -b` passes.

**Do not touch.** The driver; `could_not_run` emission (FEAT-LOOP-2026-0267).

**Verification.** The narrow tier for `implementation`, plus criterion 5.

**Escalation triggers.** If the `could_not_run` event does not carry `failure_class`, stop and say
so.
