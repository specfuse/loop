<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0256

None of these makes a clause `not_met`: each is a proof gap found by mutation probe with the unmodified code
behaving as the clause says (`GATE-01.md`, "How a mutation probe counts").

### The schema doc's class names and four keys are not asserted (clause 5)

**Criterion (clause 5, verbatim):** "`docs/concepts/monitoring-schema.md` (and its packaged copy) documents
the check".

**Evidence:** both copies of the doc were stripped of the three failure-class names and the four keys in a
scratch copy; `MonitoringExampleTests.test_doc_and_validator_agree` (`tests/test_monitoring_example.py`)
still passed, because it compares only the set of check types in the table with `CHECK_TYPES`. The real
doc names all of them.

**Re-run condition:** a test asserts both copies of the doc name `oom-killed`, `memory-near-limit`,
`restart-loop`, `window`, `sustain`, `memory_ratio` and `max_restarts` in the `resource-pressure` row, and
fails when any is removed.

### The lint's boolean refusal is not asserted (clause 5)

**Criterion (clause 5, verbatim):** "a `memory_ratio` that is not a number in (0, 1], and a `max_restarts`
that is not an integer ≥ 1".

**Evidence:** removing the `isinstance(.., bool)` exclusion for `max_restarts`, and again for `memory_ratio`,
left `tests.test_lint_monitoring_resource_pressure` green: `ResourcePressureLintTest` covers `0`, `1.5`,
`"high"`, `"3"` but not `true`. YAML reads `true` as a boolean, which Python treats as the integer 1.

**Re-run condition:** a lint test with `max_restarts: true` and `memory_ratio: true` expects one finding
naming the key each.

### The in-process controller match does not test metacharacter escaping (clause 1)

**Criterion (clause 1, verbatim):** "`api` does not match `api-worker-<hash>` or another namespace".

**Evidence:** replacing `re.escape(name)` with `name` in `_is_workload_controller`
(`specfuse/monitor/providers/azure_app_insights.py`) left `tests.test_resource_pressure` green;
`DeploymentTargetTest.test_regex_metacharacters_in_a_name_are_escaped` reaches the KQL clause, which does
escape, and the same removal there is caught. A name such as `a.b` would match a controller `axb-<hash>` in
the adapter's own filtering.

**Re-run condition:** a test with a target named `api.v2` and a ReplicaSet controller `apixv2-5c4b3a2d1`
expects no finding.
