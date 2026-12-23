---
id: FEAT-LOOP-2026-0259/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
judge_edit_acknowledged:
  paths:
    - produces_driver_helper
    - specfuse/loop/agent_policy.py
    - specfuse/loop/arm_eval.py
    - specfuse/loop/data/agent-settings.json.example
    - specfuse/loop/data/schemas/driver-event.schema.json
    - specfuse/loop/loop.py
    - specfuse/loop/session_profile.py
  reason: "it is expected outcome"
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.37.2
started_at: 2026-12-23T14:13:57.624990+00:00
duration_seconds: 145.627
cost_usd: 0.588676
input_tokens: 48
output_tokens: 15890
re_arm_count: 1
re_arm_history:
  -
    timestamp: 2026-12-23T14:20:00+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 1.4836
    prior_duration_seconds: 265.573
    reason: "First close not_met (judge agreed) on clause 6: a dispatch's permission_denials never reached the attempt_outcome event (#3817) and DenialsReachEventsTest stopped at dispatch()'s return (#3818); clause 2 lacked a non-string allow-entry case (#3819). Fixed directly under the operator's standing run-and-merge-on-green instruction (loop.py already acknowledged), then the close runs again."
cumulative_cost_usd: 1.4836
cumulative_duration_seconds: 265.573
cumulative_input_tokens: 102
cumulative_output_tokens: 31802
cumulative_attempts: 1
folded_through_re_arm: 1
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0259: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: agent sessions carry the profile (clause 1) with the right
content (clause 2), bypass needs a rationale (clause 3), denials are listed (clause 4), merge
posture is reported (clause 5), the driver applies the profile only under an agent run
(clause 6), and the docs say so (clause 7). Obligations: `.specfuse/rules/close-discipline.md`.
`GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in the `tests/test_session_profile*.py` modules or
   `tests/test_merge_posture.py`.
2. Its `## What the loop did NOT verify` names, at minimum: a real `claude` session honouring
   the flags (only argv was asserted; PLAN.md decision 1 records the one live probe), a real
   `gh api` read of a protected branch, and the post-merge checklist items in PLAN.md.
3. Each consumer-visible change — sessions under `dontAsk` with a project profile, the packaged
   `agent-settings.json.example`, the bypass opt-in keys, the denied-calls summary, the
   merge-posture warning, and the driver applying the profile under an agent run (with the
   gate's own `feature_oracle` allowed, #3816) — has one
   changelog entry written with `python3 -m specfuse.loop.changelog_fragments add`, citing #3642
   (and #3643 for the merge posture). The first entry says plainly that agent sessions no longer
   inherit personal permission settings.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
