---
id: FEAT-LOOP-2026-0269/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.38.0
started_at: 2026-12-28T22:12:38.043616+00:00
duration_seconds: 216.469
cost_usd: 1.189836
input_tokens: 68
output_tokens: 30241
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0269: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: the additive `sensitivity: security` key (clause 1), the
minimal issue and `report_fields` (clause 2), no automatic fix or merge (clause 3), gated diagnosis
(clause 4), the `security` label (clause 5), the public-repository refusal (clause 6), the companion
keys' lint (clause 7) and the docs (clause 8). Obligations: `.specfuse/rules/close-discipline.md`.
`GATE-01.md` says how a mutation probe counts, and its flag-scope table lists the paths the key
gates and those it does not.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in `tests/test_security_sensitive_*.py` or
   `tests/test_lint_monitoring_sensitivity.py`. Each "yes" row of the flag-scope table names the
   test that asserts it.
2. Its `## What the loop did NOT verify` names, at minimum: a real `gh repo view` visibility read
   and a real filed issue on a private and on a public repository, and a real `specfuse agent run`
   over a sensitive finding (PLAN.md post-merge checklist).
3. The consumer-visible change — the four keys, the minimal issue, the `security` label, the
   refusals — has one changelog entry written with
   `python3 -m specfuse.loop.changelog_fragments add`, citing #3920.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with
a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
