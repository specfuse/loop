---
feature_id: FEAT-LOOP-2026-0202
title: Bug lane skips issues that are fixed and awaiting verification
slug: skip-fixed-bugs
branch: feat/FEAT-LOOP-2026-0202-skip-fixed-bugs
roadmap_goal: The bug lane never spends a `/fix-bug` session on an issue whose fix is already merged or that the repository has marked fixed-awaiting-verification, and says so instead of staying silent or telling the operator to re-run.
autonomy_default: auto
status: active
github_issue: 3772
planned_cost_usd: 13.50
---

# Plan: Bug lane skips issues that are fixed and awaiting verification

The bug lane selects open issues triaged `bug`, excluding only `needs-human`, `blocked-wu` and
issues with an open PR. Two kinds of already-fixed issue get through. An issue a merged PR fixed
with `refs #N`, left open on purpose for operational follow-up, gets a full `/fix-bug` session
that can only rediscover the fix (#3772: about 1.1M tokens to report `could_not_proceed`). An
issue the repository moved to its own resolved/QA status (`status:resolved` on one consumer) is
triaged as a bug again, and the run summary tells the operator to re-run for it (#3447 point 3).
This feature skips both, and reports each skip.

## Decisions (2026-12-22)

The roadmap detail section, #3772 and #3447 answered the elicitation questions. The operator
delegated every decision to the drafter's recommendation; each is recorded here as an assumption.

1. **A merged fix is detected per candidate from the issue's timeline**
   (`gh api repos/{repo}/issues/{n}/timeline`): a `cross-referenced` event whose source is a
   merged pull request in the same repository counts as a fix when it was merged after the most
   recent `labeled` event applying `triage:bug` (`specfuse.loop.triage.BUG_LABEL`), or at any time
   when the timeline has no such event (a marker-only triage). One call per
   candidate, cached for the provider's lifetime (one run). A regression re-triaged after the
   merge is dispatched again; a fix merged during the run is #3447's case and is already handled.
2. **The skip escalates once, through the existing path.** `BugsProvider.execute` checks before
   starting the session; on a merged fix it starts no session and returns `STATUS_ESCALATED`
   with `target_issue` set and the reason "fix merged in #PR on <date>; is anything left, or can
   this close?". The run records it as it records every escalation (`needs-human`), which keeps
   the issue out of later runs until a human answers. The item uses one item slot and no tokens.
3. **`rules.bugs.skip_labels`: a list of label names**, default empty (no repository's labels are
   guessed). An issue carrying any of them is skipped by `BugsProvider.advertise` (reported as
   `bug #N skipped — labelled <label>`), by triage's intake (not re-triaged), and is left out of
   the run summary's "newly triaged as bug and not dispatched" list.
4. **#1583 (a `resolved` triage category) stays separate.** The label list covers the reported
   cases without changing the triage vocabulary; #1583 can build on it later.
5. **Out of scope:** closing issues automatically; reading PR bodies for keywords (the timeline's
   cross-reference already covers `closes`, `fixes` and `refs`); the escalation wording of #3773.
6. **Autonomy `auto`.** No judge-path surface is edited.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "_has_open_pr\|_HUMAN_OWNED_LABELS\|superseded\|timeline\|skip_labels" specfuse/agent specfuse/loop/agent_policy.py specfuse/loop/triage.py`.
- **Verdict:** only open PRs are checked (`_has_open_pr`); the superseded-PR check (#3447) runs
  during an item, not before it; no skip-label rule exists; nothing reads the issue timeline.
  Reused: the escalation path (`STATUS_ESCALATED` + `target_issue`), the severity-floor skip's
  reporting shape in `advertise`, and `_check_rules_bugs` for validation.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0202/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0202/T02
        file: WU-02-skip-labels.md
        depends_on: [FEAT-LOOP-2026-0202/T01]
      - id: FEAT-LOOP-2026-0202/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0202/T02]
```

## Post-merge checklist

- On the consumer from #3772, a run with the merged-fix issue still open and triaged `bug` starts
  no `/fix-bug` session for it and leaves one escalation comment naming the merged PR.

## Notes

- Ceremony: two implementation units, one gate, one terminal `close`.
