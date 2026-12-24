---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_monitor_issue_cap -v -b"
cost_budget_usd: 26.00
broad_run:
  tree: 0e76633d208e8be024b11dd4b77f79603c4f6137:12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:33456612fad772581790e03e59a818a3ee056828:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:636b5b5c21ac7e3862688e22cc8779e95a736e2b:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:9f6686209b52952b4a961a162fa8ce02d61d0581:b64b5bb7ac8f64a69a48ab9fe13146787dd6587b:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-24T17:30:44.152104+00:00
  ok: true
  failing: []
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
   positive integer and, for zero, a negative number, a boolean or a non-integer, reports one
   finding naming the component and `issue_cap`; run on such a file, the linter prints its `FAIL`
   header with that finding and exits 1. A dry run reports per component how many findings would be created
   and how many rolled up, with no `gh` call. `monitoring.yml.example` (canonical and packaged
   copy) shows a commented `issue_cap`, and `docs/concepts/monitoring-schema.md` describes the
   key, the default, the summary issue and its label. (`tests/test_monitor_issue_cap_config.py`.)
7. **A large overflow fits on pages.** A run whose one component rolls up 400 new fingerprints
   writes them across as many summary issues ("pages") as GitHub's 65,536-character body limit
   needs: every summary body the run writes is at most 65,536 characters, each of the 400
   fingerprints is held by exactly one page, the run exits 1 and the watermark advances. A second
   run seeing the same 400 creates no issue and edits each page at most once. With one page
   closed, only that page's fingerprints are released; the other pages keep theirs (#3827).
   (`tests/test_monitor_issue_cap_pages.py`.)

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
