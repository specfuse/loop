---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_memory_regression -v -b"
cost_budget_usd: 25.00
---

# Gate 1 — the memory-regression check attributes a memory rise to the release that caused it

## Definition of done

Every clause has a test class in `tests/test_memory_regression.py` (or, for clause 5, the lint,
schema-reference and docs test modules named there) that asserts its behaviour against the stub
transport. No test reaches Azure; clause 6 is the one live step.

1. **Check type and dispatch.** `memory-regression` is in `lint_monitoring.CHECK_TYPES`, the Azure
   provider has a `MemoryRegressionAdapter` the monitor CLI dispatches to, and a check run makes
   exactly one query, built from configuration only (PLAN.md decision 6). The query joins the
   component's role instances and versions (`AppRequests`, `AppDependencies`, `AppTraces`) to
   `KubePodInventory` pods by name and to their `Perf` working-set samples by pod UID.
2. **Measurement at equal age.** A pod's value is the median of its working-set samples in
   `[created + at_age, created + at_age + 15m)`, summed over its containers, or only the configured
   `container`; a pod with no sample in the slice is left out; a version's value is the median of
   its pods' values. A new version whose pods start higher than the previous version's but match
   them at `at_age` files nothing.
3. **Release selection.** The new version is evaluated once, in the first run after
   `window_after_deploy` has elapsed since its first sighting, never before and not again once the
   watermark has passed that point; its pods are those created at or after its first sighting. It
   is compared with the version of latest first sighting before it that has a measured pod; a
   version in between with no measured pod is skipped over. A pod whose telemetry reports two
   versions is left out.
4. **Firing.** A new median at least `ratio` (default `1.3`) × the previous median and at least
   `min_delta` (default `64Mi`) more files one finding; failing either threshold files nothing, and
   both boundaries are inclusive. When several evaluable releases regress, the finding names the
   newest.
5. **Findings, configuration and docs.** `check_type` and `failure_class` are `memory-regression`;
   the signature contains no version, so two regressing releases of one component fingerprint the
   same and two components apart. The context names both versions, the new one's first sighting,
   `at_age`, each version's median in MiB and pod count, the ratio and delta against the
   thresholds, up to five new-version pods with their values, and a reproduce query; no severity
   is set. When the component has versions but no pod matches any of its role instances, the run
   summary carries a skip line naming that cause. `lint_monitoring` reports, naming the key: a
   missing or unknown `deploy_signal`, a missing or invalid `window_after_deploy`, an invalid
   `at_age`, an `at_age` longer than `window_after_deploy`, a `ratio` that is not a number greater
   than 1, a `min_delta` that is neither a non-negative integer of bytes nor a `<integer>Ki|Mi|Gi`
   quantity, a `container` that is not a non-empty string, and any `targets`.
   `docs/concepts/monitoring-schema.md` (and its packaged copy) documents the check; the
   query-schema reference covers every table and column the query reads.
6. **Live parse.** The built-in `memory-regression` query runs with `| take 0` against a real Log
   Analytics workspace that has Container Insights and App Insights tables, without error
   (`TestBuiltInQueriesRunAgainstLiveWorkspace`), recorded by T04.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: a new check type; no existing
  configuration changes behaviour.
- **Flag-scope table (§3).** None.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- No unit runs against Azure; T04 is a human unit.

## Reflection notes

<written by the human at review time>
