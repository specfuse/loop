---
id: FEAT-LOOP-2026-0260/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 5.00
auto_close_disabled: true
model: sonnet
effort: high
gate_set: plannext
verdict: met
driver_version: 0.37.2
started_at: 2026-12-24T13:50:50.154438+00:00
duration_seconds: 238.148
cost_usd: 1.315917
input_tokens: 82
output_tokens: 32665
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0260: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: the cap holds (clause 1), the overflow is reported with a
non-zero exit and the watermark advances (clause 2), one summary per component is updated
(clause 3), held fingerprints stay until the summary is closed (clause 4), summary errors hold the
watermark (clause 5), and `issue_cap` is linted, dry-run visible and documented (clause 6).
Obligations: `.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in the `tests/test_monitor_issue_cap*.py` modules.
2. Its `## What the loop did NOT verify` names, at minimum: a real `gh` against GitHub (only a
   stub runner was used), the summary body's size for a flood of several hundred fingerprints
   against GitHub's body limit, and the post-merge check in PLAN.md.
3. Each consumer-visible change — the per-component cap and its default, the
   `monitoring-finding-rollup` summary issue and its hold-until-closed rule, the `rolled up`
   summary text and exit code 1 on overflow, and the `issue_cap` key — has one changelog entry
   written with `python3 -m specfuse.loop.changelog_fragments add`, citing #3593. The first entry
   says plainly that a run now creates at most 10 new issues per component by default.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
