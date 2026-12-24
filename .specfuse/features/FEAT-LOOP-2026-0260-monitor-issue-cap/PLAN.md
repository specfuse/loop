---
feature_id: FEAT-LOOP-2026-0260
title: "Monitor: cap new issues per component per run and roll the overflow into one summary issue"
slug: monitor-issue-cap
branch: feat/FEAT-LOOP-2026-0260-monitor-issue-cap
roadmap_goal: A per-component cap on issues one `specfuse monitor run` creates, with findings past it rolled into one deduplicated summary issue per component that later runs update, reported in the run summary and the exit code, with the watermark advancing for rolled-up findings.
autonomy_default: auto
status: active
github_issue: 3593
planned_cost_usd: 25.00
---

# Plan: cap new monitor issues per component and roll the overflow up

`specfuse monitor run` (`specfuse/monitor/cli.py`) hands every new fingerprint to
`record_finding` (`specfuse/monitor/issues.py`), which files one issue per fingerprint with no
upper bound. #3592 filed 339 issues in one hour, 336 for one component; past about 100 an hour
GitHub's secondary rate limit fails `gh issue create`, the filing error holds the watermark, and
the next run re-scans a wider window and tries again. The run summary's `throttled` counter
counts comment throttling on existing issues and reported 0 during that run (#3593).

## Decisions (2026-12-24)

The roadmap detail section and #3593 answered the elicitation questions. The operator decided
#3593's two open design questions on 2026-12-24: **6A** and **7A** below. The rest are the
drafter's recommendations, recorded for review.

1. **Per component, across the run.** The cap counts issues *created* for one component name
   in one `monitor run`, summed over every environment the run covers. One noisy component
   cannot use up another's slots. Updates, throttled repeats and reopens of an existing issue
   are not creations and never count.
2. **Default 10, override per component.** `components[].issue_cap` (positive integer) in
   `monitoring.yml`; absent means `DEFAULT_ISSUE_CAP = 10`. No top-level key (decision 7).
3. **One summary issue per component, found by marker.** Findings past the cap go into one
   open issue per component, labelled `monitoring-finding-rollup` (not `monitoring-finding`, so
   the quiet annotation, the findings-diagnose provider and `find_finding_issue` never see it),
   carrying a `<!-- specfuse:finding-rollup component=<name> -->` marker and a machine-readable
   meta block listing each held fingerprint with its title, occurrence count, first-seen and
   last-seen times. The body renders the same list as a table. A run writes each summary at most
   once (one create or one body edit), after the component's findings are processed.
4. **6A — a held fingerprint stays in the summary.** While a component's summary issue is open,
   a fingerprint it lists is updated in the summary (count, last seen) on every later run and is
   never filed on its own, even under the cap. Closing the summary releases them: the next
   overflow opens a new summary, and a released fingerprint that recurs goes through the normal
   path (subject to the cap). A fingerprint that already has its own issue (open, or closed inside
   the lookup window) is always handled by that issue, never rolled up.
5. **Order per finding:** own issue exists → `record_finding` as today; else listed in the open
   summary → summary entry; else under the cap → `record_finding` creates; else → new summary
   entry. `record_finding` gains `allow_create: bool = True`; with `False` and no existing issue
   it makes no `gh` write and returns `None`, so the decision uses the same lookup the call
   already does.
6. **Visible and non-zero, watermark advances.** The component's summary line reads
   `created C, updated U, throttled T, rolled up R (summary #N)` (the `rolled up` part only when
   R > 0; R counts new and held entries). The run exits 1 when any component *newly* rolled up a
   fingerprint this run (an overflow happened); a run that only updates already-held entries
   exits as it would have otherwise. Rolled-up findings count as recorded, so the environment's
   watermark advances. A failure to list, create or edit the summary is a filing error: reported,
   the watermark held, exactly as a `record_finding` error is today (#3579).
7. **7A — no separate back-off.** The per-component cap is the back-off: no run-wide ceiling and
   no reaction to GitHub's rate-limit message. A many-component flood past GitHub's limit is a
   follow-up if it is ever seen.
8. **Dry run** reports, per component, how many findings would be created and how many rolled
   up, without listing or writing the summary.
9. **Out of scope:** changing fingerprint normalisation (#3592), the comment throttle, the
   findings-diagnose provider, and any back-off beyond the cap.
10. **Autonomy `auto`.** No unit edits a judge path (`specfuse/monitor/` and
    `specfuse/loop/lint_monitoring.py` are not in the judge registry), so the close should not
    stop for an acknowledgement.
11. **Summary pages (operator decision, 2026-12-24, #3827).** The first close found that one
    summary body holds about 300 fingerprints before GitHub's 65,536-character limit; past that
    the write failed on every run, the watermark stayed held and the cap's issues kept arriving.
    A component's summary now continues on further pages: each page is an open
    `monitoring-finding-rollup` issue with the component's marker and its own meta, a fingerprint
    is held by one page, new entries fill the last page and then open another, and closing a page
    releases only its fingerprints. Decision 3's "one summary issue" reads "one summary, on as
    many pages as it needs"; a run still writes each page at most once. T04 adds this.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "record_finding\|throttled\|issue_cap\|rollup\|roll up\|FINDING_LABEL\|_write_watermark" specfuse/monitor/ specfuse/loop/lint_monitoring.py`.
- **Verdict:** no cap and no summary issue exist. Reused: `record_finding`'s lookup
  (`find_finding_issue`), `_classify`'s created/updated/throttled outcome, the filing-error
  isolation and watermark hold (#3478, #3579, #3696), the `ensure_label` path for the new label,
  `lint_monitoring._check_components` for the new key, and the `finding-meta` marker pattern for
  the summary's own meta.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0260/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0260/T02
        file: WU-02-summary-dedupe-and-hold.md
        depends_on: [FEAT-LOOP-2026-0260/T01]
      - id: FEAT-LOOP-2026-0260/T03
        file: WU-03-config-lint-docs.md
        depends_on: [FEAT-LOOP-2026-0260/T01]
      # T04: inserted after the first close found #3827 (summary body limit).
      - id: FEAT-LOOP-2026-0260/T04
        file: WU-04-summary-pages.md
        depends_on: [FEAT-LOOP-2026-0260/T02, FEAT-LOOP-2026-0260/T03]
      - id: FEAT-LOOP-2026-0260/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0260/T02, FEAT-LOOP-2026-0260/T03, FEAT-LOOP-2026-0260/T04]
```

## Post-merge checklist

- On a consumer with a component that produces more than 10 new fingerprints in one window,
  one `specfuse monitor run` creates 10 issues and one `monitoring-finding-rollup` issue, prints
  `rolled up N`, exits 1, and the next run updates that summary instead of opening another.

## Notes

- Ceremony: three implementation units, one gate, one terminal `close`.
- T02 and T03 both follow T01 and both edit `cli.py` (T02 the live filing path, T03 the
  dry-run branch), so the driver runs them one after the other.
