---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_monitor_issue_cap -v -b"
cost_budget_usd: 26.00
---

# Gate 1 — a monitor run caps new issues per component and rolls the overflow up

## Definition of done

Every clause has a test class that asserts it, in `tests/test_monitor_issue_cap.py` unless the
clause names another module. No test calls real `gh` or a real telemetry provider: `gh` is a
recording stub runner and the transport returns fixture rows, as in
`tests/test_monitor_one_issue_per_fingerprint.py`.

1. **The cap holds.** A run whose one component yields 25 new fingerprints, with no
   `issue_cap`, makes exactly 10 `gh issue create` calls for findings, plus one for the
   component's summary issue, which lists the other 15 with title, occurrence count and
   first-seen time. With `issue_cap: 3`, 3 and one summary listing 22. A second component in the
   same run gets its own 10. Updates and reopens of existing issues do not count toward the cap.
2. **Reported, non-zero, watermark advances.** That run's summary line reads
   `created 10, updated 0, throttled 0, rolled up 15 (summary #N)`, the run exits 1, and the
   environment's watermark file is rewritten to the run's `now`. A run with no overflow prints no
   `rolled up` text and exits as it does today.
3. **One summary per component, updated.** A second run finding the same 15 overflow
   fingerprints again edits the open summary issue once (no new summary), with their counts
   increased and last-seen updated; it exits 0 when nothing new was rolled up.
   (`tests/test_monitor_issue_cap_summary.py`.)
4. **Held while open, released when closed (6A).** A fingerprint listed in the open summary is
   updated there and never filed on its own, even when the run is under the cap. With the
   summary closed, the next run's overflow opens a new summary, and a released fingerprint that
   recurs under the cap gets its own issue. A fingerprint that already has its own issue is
   updated through it and never rolled up. (`tests/test_monitor_issue_cap_summary.py`.)
5. **Summary errors hold the watermark.** A failing summary listing, create or edit is reported
   on the component's line, holds the environment's watermark, and does not stop other
   components from filing. (`tests/test_monitor_issue_cap_summary.py`.)
6. **Configured, linted, documented.** `lint_monitoring` accepts `components[].issue_cap` as a
   positive integer and reports an `ERROR:` naming the component for zero, a negative number, a
   boolean or a non-integer. A dry run reports per component how many findings would be created
   and how many rolled up, with no `gh` call. `monitoring.yml.example` (canonical and packaged
   copy) shows a commented `issue_cap`, and `docs/concepts/monitoring-schema.md` describes the
   key, the default, the summary issue and its label. (`tests/test_monitor_issue_cap_config.py`.)

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** The default cap is new behaviour for every
  consumer: a run that today files more than 10 new issues for one component will file 10 and a
  summary. That is the feature's point; clause 2 pins the no-overflow path unchanged.
- **Flag-scope table (§3).** `issue_cap` applies to the one component that declares it; the
  default applies to every other component.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
