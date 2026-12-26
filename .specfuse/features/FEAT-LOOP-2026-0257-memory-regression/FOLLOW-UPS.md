<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0257

None of these makes a clause `not_met`: each is a proof gap found by mutation probe or by reading the test,
with the unmodified code behaving as the clause says (`GATE-01.md`, "How a mutation probe counts").

### The default `min_delta` is not isolated from the default `ratio` (clause 4)

**Tracked as #3857.**

**Criterion (clause 4, verbatim):** "A new median at least `ratio` (default `1.3`) × the previous median and at
least `min_delta` (default `64Mi`) more files one finding".

**Evidence:** `MEMORY_DEFAULT_MIN_DELTA` changed from `"64Mi"` to `"32Mi"` in a scratch copy; the module list
`tests.test_memory_regression` and the lint, schema and CLI modules still exit 0. `ThresholdTest.test_defaults_are_two_hours_1_3_and_64_mebibytes`
probes 390 against 300 MiB and 364 against 280 MiB (both over 64 MiB) and 343 against 280 MiB (under the ratio
too), so no case has a ratio at or above 1.3 with a delta between 32 and 64 MiB. The real default is 64Mi.

**Re-run condition:** a test with the default configuration, a ratio of at least 1.3 and a delta just under 64
MiB (for example 100 MiB against 140 MiB) files nothing, and fails when the default drops below 64Mi.

### The version median is not separated from a mean (clause 2)

**Tracked as #3858.**

**Criterion (clause 2, verbatim):** "a version's value is the median of its pods' values".

**Evidence:** `statistics.median(release["pods"].values())` replaced by `statistics.mean(...)` in a scratch
copy; every test module above still exits 0, because no test gives a version pods whose median and mean differ
across the firing threshold. The real code takes the median.

**Re-run condition:** a test where one outlier pod moves a version's mean over a threshold while its median
stays under (or the reverse), and fails when the version value becomes a mean.

### The query's join keys are not asserted (clause 1)

**Tracked as #3859.**

**Criterion (clause 1, verbatim):** "The query joins the component's role instances and versions
(`AppRequests`, `AppDependencies`, `AppTraces`) to `KubePodInventory` pods by name and to their `Perf`
working-set samples by pod UID".

**Evidence:** in a scratch copy, the `KubePodInventory` projection `AppRoleInstance = Name` became `AppRoleInstance
= PodUid`, and separately the `Perf` join `on PodUid` became `on container`; both runs exit 0. The stub transport
returns canned rows and never evaluates KQL, and the live parse (`| take 0`) checks that tables and columns
resolve, not what the joins match. The real query joins by name and by pod UID.

**Re-run condition:** a test asserts the built query text contains the pod-name join (`Name` to
`AppRoleInstance`) and the pod-UID join to `Perf` (`PodUid` from `InstanceName`), and fails when either key
changes.

### The lint accepts a `Ti` quantity and no test refuses it (clause 5)

**Tracked as #3860.**

**Criterion (clause 5, verbatim):** "a `min_delta` that is neither a non-negative integer of bytes nor a
`<integer>Ki|Mi|Gi` quantity".

**Evidence:** the pattern `^\d+(Ki|Mi|Gi)$` in `lint_monitoring.py` widened to `(Ki|Mi|Gi|Ti)` in a scratch copy;
`tests.test_lint_monitoring_memory_regression` still exits 0. `test_bad_min_delta` refuses `64MB`, `Mi`, `64 Mi`,
`64mi`, `-1`, `1.5`, `true` and `[1]` but not `1Ti`. The real lint refuses it.

**Re-run condition:** `test_bad_min_delta` includes `1Ti` and fails when the pattern accepts it.

### The schema doc's keys, defaults and skip line are not asserted (clause 5)

**Tracked as #3861.**

**Criterion (clause 5, verbatim):** "`docs/concepts/monitoring-schema.md` (and its packaged copy) documents the
check".

**Evidence:** `MonitoringExampleTests.test_doc_and_validator_agree` compares only the set of check types in the
`## Check types` table with `CHECK_TYPES`, so a `memory-regression` row stripped of `at_age`, `ratio`,
`min_delta`, `container` and the skip behaviour would still pass (read from the test; not probed). The real doc
names them. The same gap was found for `resource-pressure` in FEAT-LOOP-2026-0256 (#3843).

**Re-run condition:** a test asserts both copies of the doc name `at_age`, `ratio`, `min_delta`, `container`,
`deploy_signal` and `window_after_deploy` in the `memory-regression` row, and fails when any is removed.
