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
started_at: 2026-12-24T17:34:43.454743+00:00
duration_seconds: 102.237
cost_usd: 0.708138
input_tokens: 42
output_tokens: 13678
re_arm_count: 3
re_arm_history:
  -
    timestamp: 2026-12-24T14:10:00+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 1.315917
    prior_duration_seconds: 238.148
    reason: "First close met, but its follow-up #3827 showed a summary of more than about 300 fingerprints cannot be written (GitHub's 65,536-character body limit), so #3592's flood would hold the watermark on every run. Operator chose several summary pages per component (decision 11): clause 7 added, T04 implements it, then the close runs again."
  -
    timestamp: 2026-12-24T17:25:00+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 1.066369
    prior_duration_seconds: 183.123
    reason: "Second close met, judge lowered to not_met on clause 6: the clause said the linter reports an `ERROR:`, but lint_monitoring prints a `FAIL` header with one finding per line and has no `ERROR:` token (#3834, #3831). A drafting error in the clause, not the code: clause 6 now states the linter's real output and IssueCapLintCliTest runs the linter on a bad file. #3832 fixed too (pages test asserts the literal 65536; a probe raising the constant now fails). Then the close runs again."
  -
    timestamp: 2026-12-24T17:45:00+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 0.966903
    prior_duration_seconds: 167.363
    reason: "Third close found every clause held and recorded met in RETROSPECTIVE.md (the judge agreed met), but the re-arm had left the second run's judge-lowered `verdict: not_met` in this frontmatter and the close did not rewrite it, so not_met stood. Re-armed with the stale verdict removed so the close records its own."
cumulative_cost_usd: 3.349189
cumulative_duration_seconds: 588.634
cumulative_input_tokens: 220
cumulative_output_tokens: 82324
cumulative_attempts: 3
folded_through_re_arm: 3
---

# G1-CLOSE — terminal close

**Objective.** Close FEAT-LOOP-2026-0260: record, per Definition-of-done clause, what the gate
proved and by which test, and what it did not reach.

**Context.** The feature's only gate: the cap holds (clause 1), the overflow is reported with a
non-zero exit and the watermark advances (clause 2), one summary per component is updated
(clause 3), held fingerprints stay until the summary is closed (clause 4), summary errors hold the
watermark (clause 5), `issue_cap` is linted, dry-run visible and documented (clause 6), and a
large overflow is written across summary pages (clause 7, added with T04 after the first close
found #3827). Rerun every clause, rewrite `RETROSPECTIVE.md` and `FOLLOW-UPS.md` for the current
code, and record #3827 as discharged when clause 7 holds. Clause 6 was reworded after the second
close to the linter's real output (`FAIL` header, exit 1; #3831, #3834), with `IssueCapLintCliTest`
added; #3832 was fixed by asserting the literal 65536 in the pages test.
Obligations: `.specfuse/rules/close-discipline.md`. `GATE-01.md` says how a mutation probe counts.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per clause in `GATE-01.md`, the test class that proves it, and that
   no `unittest.skip` survives in the `tests/test_monitor_issue_cap*.py` modules.
2. Its `## What the loop did NOT verify` names, at minimum: a real `gh` against GitHub (only a
   stub runner was used), GitHub's own acceptance of a summary page near the body limit (the
   tests measure length only), and the post-merge check in PLAN.md.
3. Each consumer-visible change — the per-component cap and its default, the
   `monitoring-finding-rollup` summary issue, its pages and its hold-until-closed rule, the `rolled up`
   summary text and exit code 1 on overflow, and the `issue_cap` key — has one changelog entry
   written with `python3 -m specfuse.loop.changelog_fragments add`, citing #3593 (the pages also cite #3827); edit the existing
   fragments rather than adding duplicates. The first entry
   says plainly that a run now creates at most 10 new issues per component by default.
4. `RETROSPECTIVE.md` has a `## Cost analysis` reconciling spend against `planned_cost_usd` and
   `events.jsonl`.
5. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Production code and tests: a gap the close finds is a follow-up, not a fix made
here.

**Verification.** The `plannext` gate set the driver runs for a close, and `specfuse lint --closing`.

**Escalation triggers.** A clause the code contradicts, or one with no test class, is `not_met`
with a follow-up naming it; a proof gap with correct code is a follow-up only (`GATE-01.md`).
