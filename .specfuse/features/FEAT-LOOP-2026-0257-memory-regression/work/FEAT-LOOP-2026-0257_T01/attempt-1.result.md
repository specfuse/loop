```result
status: complete
summary: Added MemoryRegressionAdapter with one config-built query (App role instances and versions to KubePodInventory to Perf working-set medians at at_age), registered memory-regression, and wrote tests/test_memory_regression.py.
forward_note: The adapter already applies the evaluable-window and watermark rule, previous-version selection, container filter and inclusive ratio/min_delta thresholds, so T02 should add tests more than code. T02 still needs the pod-created-at-or-after-first-sighting filter (the query returns a `created` column), the two-versions-per-pod exclusion, and the skip line; the query already emits one row per (version, pod). Lint (T03) is only registered in CHECK_TYPES and _TARGETLESS_CHECK_TYPES, with no key validation yet; ratio, min_delta and at_age are validated only inside the adapter and raise ValueError. specfuse/monitor/artifact.py has its own _TARGETLESS_CHECK_TYPES mirror, so I added memory-regression there too.
files_changed:
  - specfuse/monitor/providers/azure_app_insights.py
  - specfuse/monitor/cli.py
  - specfuse/monitor/artifact.py
  - specfuse/loop/lint_monitoring.py
  - tests/test_memory_regression.py
  - tests/test_app_insights_query_schema_check.py
acceptance_criteria:
  - text: "Red first: tests/test_memory_regression.py (new) fails on HEAD; classes include DispatchTest, RegressionFiresTest, ArtifactShapeTest"
    met: true
    evidence: The file is new in this change, so it cannot exist at HEAD; it has all three classes. I did not run it against HEAD, because the unit forbids git.
  - text: "DispatchTest: CLI resolves memory-regression to MemoryRegressionAdapter; a run makes one run_query call naming the component with no returned-row value"
    met: true
    evidence: test_cli_resolves_the_adapter_for_the_azure_provider and test_a_check_run_makes_exactly_one_query_built_from_configuration, which asserts the component name is in the query and no pod or version from the rows is.
  - text: "RegressionFiresTest: 300 MiB vs 500 MiB files one finding; 310 MiB files nothing"
    met: true
    evidence: test_a_clear_rise_at_equal_age_files_one_finding and test_a_small_rise_files_nothing.
  - text: "ArtifactShapeTest: check_type/failure_class memory-regression; signature has no version; context names both versions, medians in MiB, pod counts and a reproduce query"
    met: true
    evidence: ArtifactShapeTest. test_signature_carries_no_version shows one fingerprint across two regressing releases, and test_two_components_fingerprint_apart shows different components differ. test_context_names_versions_medians_pod_counts_and_a_reproduce_query covers the context.
  - text: "tests.test_memory_regression and the seven named modules pass; the MemoryRegressionAdapter import works"
    met: true
    evidence: 224 tests ran, OK with 1 skipped (the opt-in live class). The import one-liner succeeds. The narrow selection from `python3 -m specfuse.loop.loop --show-narrow` (tests.test_memory_regression plus tests.test_app_insights_query_schema_check) also passes.
```
