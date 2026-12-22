---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_bug_lane_skip_fixed -v -b"
cost_budget_usd: 18.00
---

# Gate 1 — the bug lane skips already-fixed issues and says so

## Definition of done

Every clause has a test class in `tests/test_bug_lane_skip_fixed.py` that asserts it against a
stub runner. No test calls GitHub.

1. **Merged fix, no session.** For a `bug` candidate whose timeline has a `cross-referenced` event
   from a merged PR in the same repository, merged after the latest `labeled` event applying
   `triage:bug` (or at any time when there is none), `BugsProvider.execute` starts no `claude` session and returns
   `STATUS_ESCALATED` with `target_issue` the issue and a reason naming the PR number and its merge
   date; `spend` and `cost_usd` (if present) are zero.
2. **What does not count.** A cross-reference from an open or closed-unmerged PR, from an issue,
   from another repository, or from a PR merged before the latest bug labelling, does not skip the
   issue: the session is dispatched as today. An unreadable timeline (runner error) dispatches as
   today and reports one line saying the check could not run.
3. **One call per candidate per run.** The timeline is fetched at most once per issue per provider
   instance, however many times `execute` or `advertise` runs.
4. **`skip_labels`.** With `rules.bugs.skip_labels: ["status:resolved"]`, a `bug` issue carrying
   that label is not advertised by `BugsProvider` and a line `bug #N skipped — labelled
   status:resolved` is reported; triage's `advertise` offers no item for an untriaged issue
   carrying it; the run summary's newly-triaged-not-dispatched list leaves it out. Without the
   key, nothing changes. `validate_agent_policy` reports an `ERROR:` naming
   `rules.bugs.skip_labels` for a value that is not a list of non-empty strings.
5. **Documented.** `.specfuse/agent-policy.yml.example` shows `skip_labels` (commented, with an
   example) and `docs/lifecycles.md`'s bug-lane section says which issues the lane skips and why.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** The merged-fix check changes behaviour for
  existing repositories with no opt-in: an issue it skips would have been dispatched. Intended
  (#3772); the escalation names the PR, so a wrong skip is visible and a human can unpark it.
- **Flag-scope table (§3).** None.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
