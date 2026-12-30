---
id: FEAT-LOOP-2026-0266/G1-CLOSE
type: close
status: done
planned_cost_usd: 5.00
auto_close_disabled: true
model: sonnet
effort: high
gate_set: plannext
verdict: met
judge_edit_acknowledged:
  paths:
    - .specfuse/rules/close-discipline.md
    - .specfuse/rules/result-contract.md
    - .specfuse/rules/verification-discipline.md
    - .specfuse/verification.yml.example
    - specfuse/loop/changelog_fragments.py
    - specfuse/loop/data/rules/close-discipline.md
    - specfuse/loop/data/rules/result-contract.md
    - specfuse/loop/data/rules/verification-discipline.md
    - specfuse/loop/data/schemas/driver-event.schema.json
    - specfuse/loop/data/templates/WU.template.md
    - specfuse/loop/data/verification.yml.example
    - specfuse/loop/judge.py
    - specfuse/loop/loop.py
  reason: "No point to re-run expansive tests if there is no code change"
driver_version: 0.38.0
started_at: 2026-12-30T00:25:15.230227+00:00
attempts: 1
duration_seconds: 1167.734
cost_usd: 2.081667
input_tokens: 114
output_tokens: 52205
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0266: record, per Definition-of-done clause, what the gate proved
and by which test, and what it did not reach.

**Context.** The feature's only gate: where a `tier: close` gate runs (clause 1), once per tree
before the terminal close (clause 2), the reuse key (clause 3), reuse events (clause 4), the red
halt (clause 5), the close and the judge told (clause 6), docs and rules (clause 7). Obligations:
`.specfuse/rules/close-discipline.md`; this close runs under `full` (PLAN.md decision 26).
`GATE-01.md` says how a mutation probe counts and lists, in its flag-scope table, which paths run a
`tier: close` gate. This repository declares no `tier: close` gate, so this close cannot itself show
the saving (decision 27). This feature edits judge surfaces (`loop.py`, `judge.py`,
`changelog_fragments.py`, `.specfuse/rules/`, the packaged rules, templates, schemas and
`verification.yml.example`), so the driver halts before this close for the operator's
`judge_edit_acknowledged`: never write that field.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that no
   `unittest.skip` survives in `tests/test_close_suite_*.py`, `tests/test_reuse_tree_key.py` or
   `tests/test_gate_tier_values.py`. Each "yes" and "no" row of the flag-scope table names the test
   that asserts it.
2. `## Measurements` states whether this close's own broad run was fresh or reused (its
   `broad_run_result` or `broad_run_reused` event), and records the prediction for the first
   consumer re-close after a bookkeeping-only change: one `close_suite_reused`, no
   `close_suite_result`, zero suite seconds in the close.
3. Its `## What the loop did NOT verify` names, at minimum: a real consumer suite moved to
   `tier: close`, a real re-close reusing it, and a real red close suite halting (PLAN.md post-merge
   checklist), and the known limit that a stray committed file still moves the key (decision 15).
4. The consumer-visible change (`tier: close`, the `close_suite:` record, the three events, the
   changelog-insensitive reuse key, the `close_suite` activity and the unknown-tier configuration
   error) has one changelog entry written with `python3 -m specfuse.loop.changelog_fragments add`,
   citing #3840.
5. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`; `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met` with a
follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
