```result
status: complete
summary: ResourcePressureAdapter now files memory-near-limit and restart-loop from the same single Container Insights query (KubePodInventory left-joined to Perf), with check- and target-level sustain/memory_ratio/max_restarts overrides.
forward_note: Query rows now carry restarts, status_reason and a dynamic `samples` list (Perf join); the Perf samples repeat on every snapshot row of a container and the adapter dedups them. T03 lint should reuse the adapter's validation rules for sustain, memory_ratio and max_restarts. T05 live parse is the first real run of the join.
files_changed:
  - specfuse/monitor/providers/azure_app_insights.py
  - tests/test_resource_pressure.py
  - tests/test_app_insights_query_schema_check.py
acceptance_criteria:
  - text: "Red first: new classes MemoryNearLimitTest, RestartLoopTest and ThresholdOverrideTest in tests/test_resource_pressure.py fail on HEAD."
    met: true
    evidence: "Wrote the three classes before any adapter change; the module ran 53 tests with failures=10, errors=13, then passed after the implementation."
  - text: "MemoryNearLimitTest: 0.90 x limit for 30 minutes files one memory-near-limit with peak and limit in MiB; one 0.80 sample inside the span, no limit samples, or no samples in the span file nothing."
    met: true
    evidence: "test_sustained_use_near_the_limit_files_one_finding, test_context_gives_peak_and_limit_in_mib_pod_and_container, test_one_sample_below_the_ratio_inside_the_span_files_nothing, test_no_limit_sample_files_nothing, test_no_working_set_sample_in_the_span_files_nothing"
  - text: "RestartLoopTest: 2 -> 5 within window files one restart-loop with the count; 2 -> 4 files nothing; CrashLoopBackOff files one regardless of count."
    met: true
    evidence: "test_restarts_at_the_threshold_file_one_finding_with_the_count, test_fewer_restarts_file_nothing, test_crash_loop_back_off_files_one_regardless_of_count"
  - text: "ThresholdOverrideTest: check-level memory_ratio 0.95 stops the 0.90 case; target-level 0.85 files it again; max_restarts and sustain likewise; three classes on one workload are three findings with three fingerprints."
    met: true
    evidence: "test_check_level_memory_ratio_stops_the_case, test_target_level_memory_ratio_wins_over_the_check, test_max_restarts_at_check_level_and_per_target, test_sustain_at_check_level_and_per_target, test_the_three_classes_on_one_workload_are_three_fingerprints"
  - text: "python3 -m unittest tests.test_resource_pressure -b passes, and so do tests.test_app_insights_query_schema_check, tests.test_app_insights_workspace_schema, tests.test_app_insights_adapters, tests.test_monitor_cli."
    met: true
    evidence: "Ran all five modules together: 119 tests, OK (skipped=1, the opt-in live workspace class). ruff check specfuse .specfuse/scripts tests scripts: All checks passed."
```
