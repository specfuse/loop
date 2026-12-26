---
id: FEAT-LOOP-2026-0257/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.50
effort: high
produces:
  - specfuse/monitor/providers/azure_app_insights.py
  - specfuse/monitor/cli.py
  - tests/test_memory_regression.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T16:30:18.707300+00:00
duration_seconds: 159.351
cost_usd: 0.708578
input_tokens: 36
output_tokens: 25859
---

# T02 — equal-age measurement, release selection, thresholds and the skip line

**Objective.** The adapter applies PLAN.md decisions 2, 3, 4 and 7 in full, so a finding means "this
release uses more memory than the previous one at the same pod age" and a check that cannot see any
pod says so.

**Context.** `FEAT-LOOP-2026-0257/T02`; `GATE-01.md` clauses 2, 3, 4 and the skip-line sentence of
5; PLAN.md decisions 2–4 and 7. Builds on T01's `MemoryRegressionAdapter` and query. The watermark
rule: `_evaluable_deployment` in `azure_app_insights.py` (#3692); reuse its rule, not necessarily
the function, since this check's rows carry no counts. The skip line: `_process_check` collects an
adapter's `skipped_targets`, and the run summary in `specfuse/monitor/cli.py` prints them reading
`subscription` and `function` (a Service Bus shape, `SkippedTarget` in `azure_service_bus.py`); give
this adapter a skip record the summary prints as
`<env>/<component>: skipped memory-regression — <reason>`, keeping the existing Service Bus lines
byte-identical. Decide "versions but no matching pod" from what the one query returns (for example
a row per version even when no pod joined); do not add a second query.

**Acceptance criteria.**

1. Red first: new classes in `tests/test_memory_regression.py` fail on HEAD: `EqualAgeTest`,
   `ReleaseSelectionTest`, `ThresholdTest`, `NoMatchingPodTest`.
2. `EqualAgeTest`: a pod's value is the median of its samples in
   `[created + at_age, created + at_age + 15m)`; samples outside the slice are ignored; containers
   are summed, or only `container` when set; a pod with no sample in the slice is left out; a new
   version 1.8× higher at 10 minutes of age but equal at `at_age` files nothing.
3. `ReleaseSelectionTest`: a new version whose first sighting plus `window_after_deploy` is after
   the reference time files nothing; one whose window ended at or before the watermark `since`
   files nothing; pods created before the new version's first sighting do not count for it; the
   previous version is the latest earlier one with a measured pod (an in-between version with none
   is skipped); a pod reporting two versions is left out; of two evaluable regressing releases, the
   finding names the newer.
4. `ThresholdTest`: exactly `ratio` × and exactly `min_delta` more fires; just under either does
   not; a ratio met with a delta under `min_delta` (small pods) does not; `at_age`, `ratio`,
   `min_delta` (`64Mi`, `1Gi`, an integer of bytes) and `container` set on the check change the
   result as configured; defaults are `2h`, `1.3`, `64Mi`.
5. `NoMatchingPodTest`: query rows with versions but no joined pod yield no finding and one skip
   record, and the CLI run summary prints it in the format above; a run whose pods do match prints
   no skip line; the Service Bus skip-line tests still pass unchanged.
6. `python3 -m unittest tests.test_memory_regression -b` passes, and so do `tests.test_monitor_cli`,
   `tests.test_resource_pressure` and every test module that names `skipped_targets`.

**Do not touch.** Lint, docs and examples (T03); the query's table and column set unless a rule
needs a column T01 left out (then update the schema reference too).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 6.

**Escalation triggers.** If the skip record cannot be printed without changing the Service Bus
skip lines, block and show both formats.
