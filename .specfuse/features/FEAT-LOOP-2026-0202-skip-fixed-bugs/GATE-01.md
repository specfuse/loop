---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_bug_lane_skip_fixed -v -b"
cost_budget_usd: 18.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:25e075cd8808579e927e40b8c64e5cb0371b6f57:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:a6a291bb1c4713a428a299bc8908095b1a9be099:adbdf344fda13d46ec7c33701495fb2cc6873485:bbd1aea514612d76722a18c7aece7c767cf1a076:bc7027c17c0d5f1fb9431776f3b2fc0ef630194a:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f7c9e896ecbc3b5002fcd654b9a48af5ea0e9257:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-22T15:40:27.624571+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=2,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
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
