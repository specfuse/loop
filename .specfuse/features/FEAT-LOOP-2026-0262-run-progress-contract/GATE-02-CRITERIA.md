### T04#1

- **criterion:** `python3 -m unittest tests.test_halt_decisions_pinned -v -b` passes on the current tree,
- **oracle:** python3 -m unittest tests.test_halt_decisions_pinned -v -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** tests/test_halt_decisions_pinned.py, tests/test_status_plan_contract.py

### T04#2

- **criterion:** P7 has a positive control: the same fixture with a clean predicate arms the next gate and
- **oracle:** python3 -m unittest tests.test_halt_decisions_pinned.TestP7AutoArm -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** tests/test_halt_decisions_pinned.py, tests/test_status_plan_contract.py

### T04#3

- **criterion:** Where today's behaviour surprised you (it differs from the table above, or from the hub's
- **oracle:** python3 -m unittest tests.test_halt_decisions_pinned -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** tests/test_halt_decisions_pinned.py, tests/test_status_plan_contract.py

### T04#4

- **criterion:** The module runs in under 60 s on this machine; the result block's `notes` gives the
- **oracle:** /usr/bin/time -p python3 -m unittest tests.test_halt_decisions_pinned -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** tests/test_halt_decisions_pinned.py, tests/test_status_plan_contract.py

### T04#5

- **criterion:** `tests/test_status_plan_contract.py` exists as gate 2's oracle skeleton: a
- **oracle:** python3 -m unittest tests.test_status_plan_contract -v -b && ! grep -q "unittest.skip" tests/test_status_plan_contract.py
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** tests/test_halt_decisions_pinned.py, tests/test_status_plan_contract.py

### T05#1

- **criterion:** `python3 -m unittest tests.test_halt_decisions_pinned -v -b` passes, and
- **oracle:** python3 -m unittest tests.test_halt_decisions_pinned -v -b && shasum -a 256 tests/test_halt_decisions_pinned.py
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_stop_rules.py, tests/test_status_contract.py

### T05#2

- **criterion:** Each site in the T04 table now calls its `stop_rules` function; a test in
- **oracle:** python3 -m unittest tests.test_stop_rules.TestDriverCallsStopRules -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_stop_rules.py, tests/test_status_contract.py

### T05#3

- **criterion:** `tests/test_stop_rules.py` unit-tests each function on plain data, including `next_stop`
- **oracle:** python3 -m unittest tests.test_stop_rules -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_stop_rules.py, tests/test_status_contract.py

### T05#4

- **criterion:** `python3 -m unittest tests.test_status_contract tests.test_arm_wiring tests.test_human_work_unit tests.test_gate_budget_post_dispatch -b`
- **oracle:** python3 -m unittest tests.test_status_contract tests.test_arm_wiring tests.test_human_work_unit tests.test_gate_budget_post_dispatch -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/stop_rules.py, specfuse/loop/loop.py, tests/test_stop_rules.py, tests/test_status_contract.py

### T06#1

- **criterion:** **The oracle scenario.** `TestPlanAndHaltAt` builds a three-gate fixture (gate 1 `passed`,
- **oracle:** python3 -m unittest tests.test_status_plan_contract.TestPlanAndHaltAt.test_review_dial_stops_at_gate_end_and_needs_a_person -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T06#2

- **criterion:** **Positive control.** The same fixture with `autonomy_default: auto` and a clean predicate
- **oracle:** python3 -m unittest tests.test_status_plan_contract.TestPlanAndHaltAt.test_auto_dial_with_a_clean_predicate_arms_the_next_gate -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T06#3

- **criterion:** **Same code, not a copy.** For each `stop_rules` function `next_stop` composes, a test
- **oracle:** python3 -m unittest tests.test_status_plan_contract.TestSameCodeNotACopy -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T06#4

- **criterion:** One test per other `kind` (`arm`, `human`, `budget`, `blocked`, `done`) reads `halt_at`
- **oracle:** python3 -m unittest tests.test_status_plan_contract.TestOtherKinds -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T06#5

- **criterion:** `tests.test_status_contract.TestDocumentedKeys` passes with both keys documented, and
- **oracle:** python3 -m unittest tests.test_status_contract.TestDocumentedKeys -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T06#6

- **criterion:** `python3 -m unittest tests.test_halt_decisions_pinned tests.test_stop_rules tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b`
- **oracle:** python3 -m unittest tests.test_halt_decisions_pinned tests.test_stop_rules tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/progress.py, specfuse/loop/loop.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_status_plan_contract.py, tests/test_status_contract.py, tests/test_parallel_dispatch_oracle.py

### T07#1

- **criterion:** `tests.test_status_plan_contract.TestEta` passes, skip removed: on T06's three-gate fixture
- **oracle:** python3 -m unittest tests.test_status_plan_contract.TestEta -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/eta.py, specfuse/loop/progress.py, scripts/eta_backtest.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_eta.py, tests/test_status_plan_contract.py, tests/test_parallel_dispatch_oracle.py, tests/test_run_progress.py

### T07#2

- **criterion:** `tests/test_eta.py` covers: pause gaps dropped; the four-sample fallback to repo history
- **oracle:** python3 -m unittest tests.test_eta -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/eta.py, specfuse/loop/progress.py, scripts/eta_backtest.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_eta.py, tests/test_status_plan_contract.py, tests/test_parallel_dispatch_oracle.py, tests/test_run_progress.py

### T07#3

- **criterion:** `python3 scripts/eta_backtest.py` exits 0 on this repo and prints both sections. **The
- **oracle:** python3 scripts/eta_backtest.py
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/eta.py, specfuse/loop/progress.py, scripts/eta_backtest.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_eta.py, tests/test_status_plan_contract.py, tests/test_parallel_dispatch_oracle.py, tests/test_run_progress.py

### T07#4

- **criterion:** `docs/status-file.md` documents `eta` (keys, `to`'s values, when it is `null`, that it is
- **oracle:** cmp docs/status-file.md specfuse/loop/data/docs/status-file.md && python3 -m unittest tests.test_status_contract.TestDocumentedKeys.test_keys_the_gate_adds_are_written_in_the_collecting_run -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/eta.py, specfuse/loop/progress.py, scripts/eta_backtest.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_eta.py, tests/test_status_plan_contract.py, tests/test_parallel_dispatch_oracle.py, tests/test_run_progress.py

### T07#5

- **criterion:** `python3 -m unittest tests.test_eta tests.test_status_plan_contract tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b`
- **oracle:** python3 -m unittest tests.test_eta tests.test_status_plan_contract tests.test_status_contract tests.test_parallel_dispatch_oracle tests.test_run_progress tests.test_scaffold_data_in_sync -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `9fe40d5b55df61b36d6a84fdfd8d3ce54dfb13c5`
- **attempt:** `1`
- **covers:** specfuse/loop/eta.py, specfuse/loop/progress.py, scripts/eta_backtest.py, docs/status-file.md, specfuse/loop/data/docs/status-file.md, tests/test_eta.py, tests/test_status_plan_contract.py, tests/test_parallel_dispatch_oracle.py, tests/test_run_progress.py
