### tests: PASS
```
$ python3 -m unittest tests.test_halt_decisions_pinned -v -b
test_clean_predicate_arms_next_gate_and_dispatches_nothing_more (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_clean_predicate_arms_next_gate_and_dispatches_nothing_more)
P7 positive — fixture: write_armable_feature, dial `auto`, gate 1 = ... ok
test_dispatching_last_unit_then_arming_stops_before_next_gate (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_dispatching_last_unit_then_arming_stops_before_next_gate)
P7 — fixture: write_armable_feature, dial `auto`, gate 1 = [T01 ... ok
test_judge_editing_hit_arms_nothing (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_judge_editing_hit_arms_nothing)
P7 negative control — same fixture as the clean test, but one ... ok
test_rerun_on_awaiting_review_gate_with_all_units_done (tests.test_halt_decisions_pinned.TestP8TerminalAndRerun.test_rerun_on_awaiting_review_gate_with_all_units_done)
P8 — fixture: write_armable_feature, gate 1 `awaiting_review`, ... ok
test_terminal_gate_end_parks_awaiting_review_rc0_no_arm (tests.test_halt_decisions_pinned.TestP8TerminalAndRerun.test_terminal_gate_end_parks_awaiting_review_rc0_no_arm)
P8 — fixture: write_armable_feature, gate 1 `passed`, gate 2 ... ok

----------------------------------------------------------------------
Ran 16 tests in 7.240s

OK
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/tests-20261224T205404541662Z.log
```

### lint: PASS
```
$ ruff check specfuse .specfuse/scripts tests scripts
All checks passed!
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/lint-20261224T205404562106Z.log
```

### changelog-fragments: PASS
```
$ python3 -m specfuse.loop.changelog_fragments check
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/changelog-fragments-20261224T205404620734Z.log
```

### agent-policy-example-lint: PASS
```
$ python3 .specfuse/scripts/lint_agent_policy.py .specfuse/agent-policy.yml.example && python3 .specfuse/scripts/lint_agent_policy.py .specfuse/agent-policy.yml
WARN: queue: 'FEAT-LOOP-2026-0223' is roadmap status 'done'
WARN: queue: 'FEAT-LOOP-2026-0259' is roadmap status 'done'
WARN: queue: 'FEAT-LOOP-2026-0202' is roadmap status 'done'
WARN: queue: 'FEAT-LOOP-2026-0261' is roadmap status 'done'
WARN: queue: 'FEAT-LOOP-2026-0260' is roadmap status 'done'
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/agent-policy-example-lint-20261224T205404734713Z.log
```

### event-type-gate: PASS
```
$ python3 .specfuse/scripts/event_type_gate.py
ok: no validation errors across 103 events.jsonl file(s), 9122 event(s) checked
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/event-type-gate-20261224T205405106022Z.log
```

### roadmap-link-gate: PASS
```
$ python3 .specfuse/scripts/roadmap_link_gate.py
roadmap link lint: checked roadmap.md + roadmap-archive.md link graph — 0 error(s), 0 warning(s)
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/roadmap-link-gate-20261224T205405178112Z.log
```

### arm-sweep-gate: PASS
```
$ python3 .specfuse/scripts/arm_sweep_gate.py
branch-observation table:
  budget_projection          observed=[clean, fired]; NEVER not_evaluable
  judge_editing              observed=[clean, fired]; NEVER not_evaluable
  decision_class_paths       observed=[clean, fired]; NEVER not_evaluable
  retroactive_edits          observed=[clean, fired]; NEVER not_evaluable
  drift_caps                 observed=[clean, fired]; NEVER not_evaluable
  missing_provenance         observed=[clean, fired]; NEVER not_evaluable
  open_questions_human_only  observed=[clean, fired]; NEVER not_evaluable
  plan_next_lint             observed=[clean, fired]; NEVER not_evaluable
evaluable=64 evaluated=64 could_not_evaluate=0 excluded_no_baseline=45
ok: 64 evaluable feature(s) swept clean, no not_evaluable verdicts
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/arm-sweep-gate-20261224T205405852806Z.log
```

### monitoring-example-lint: PASS
```
$ python3 .specfuse/scripts/lint_monitoring.py .specfuse/monitoring.yml.example
OK — monitoring config is structurally valid (or absent).
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/monitoring-example-lint-20261224T205405907949Z.log
```

### feature_oracle: FAIL
```
$ python3 -m unittest tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract -v -b

======================================================================
ERROR: test_status_plan_contract (unittest.loader._FailedTest.test_status_plan_contract)
----------------------------------------------------------------------
ImportError: Failed to import test module: test_status_plan_contract
Traceback (most recent call last):
  File "/opt/homebrew/Cellar/python@3.14/3.14.6/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
ModuleNotFoundError: No module named 'tests.test_status_plan_contract'


----------------------------------------------------------------------
Ran 38 tests in 26.452s

FAILED (errors=1)
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/feature_oracle-20261224T205432520379Z.log
```

## Rejected working-tree diff (discarded by git reset on block)

```diff
diff --git a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
index cd972de8..99d0ce60 100644
--- a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
+++ b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
@@ -1,14 +1,16 @@
 ---
 id: FEAT-LOOP-2026-0262/T04
 type: implementation
-status: pending
-attempts: 0
+status: in_progress
+attempts: 1
 planned_cost_usd: 3.00
 produces:
   - tests/test_halt_decisions_pinned.py
 model: sonnet
 effort: medium
 gate_set: code
+driver_version: 0.37.2
+started_at: 2026-12-24T20:51:59.208436+00:00
 ---
 
 # T04 — pin today's stop and arm decisions with characterization tests
--- /dev/null
+++ b/tests/test_halt_decisions_pinned.py
+#
+# Copyright 2026 Specfuse contributors
+# Licensed under the Apache License, Version 2.0. See LICENSE.
+#
+"""FEAT-LOOP-2026-0262/T04 — characterization of today's stop and arm decisions.
+
+Each test drives `loop.run()` once (one gate per process) with a stubbed agent
+session and asserts the observable outcome only: return code, which units were
+dispatched and in what order, gate/unit status on disk, and event types. These
+pin what the code DOES, not what it should do; T05's extraction must keep them
+green without edits and T06's `halt_at` reports these decisions.
+
+Pins: P1 gate entry, P2 drafts, P3 human unit, P4 budget, P5 blocked_human,
+P6 gate end under non-auto dial, P7 gate end under auto, P8 terminal / re-run.
+"""
+
+from __future__ import annotations
+
+import contextlib
+import io
+import os
+import re
+import subprocess
+import unittest
+from pathlib import Path
+from unittest import mock
+
+from specfuse.loop.plan_baseline import load_plan_graph, write_baseline_if_absent
+
+from tests._loop_loader import load_loop
+from tests._workspace import integration_workspace, write_stub_deliverable
+from tests.test_arm_wiring import (
+    _git, _read_events, _read_frontmatter, write_armable_feature,
+)
+
+loop = load_loop()
+
+FID = "FEAT-2026-9100"
+NEXT_GATE_WUS = [f"WU-T{n:02d}.md" for n in range(11, 18)]
+
+
+def _status(path: Path) -> str:
+    return _read_frontmatter(path).get("status", "")
+
+
+def _set_status(path: Path, status: str) -> None:
+    path.write_text(re.sub(r"^status: .*$", f"status: {status}",
+                           path.read_text(), count=1, flags=re.MULTILINE))
+
+
+def _commit_all(root: Path, msg: str) -> None:
+    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
+    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", msg],
+                   check=True)
+
+
+class _Harness(unittest.TestCase):
+    """One `loop.run()` against a temp repo with a recording session stub."""
+
+    def setUp(self):
+        self._cwd = os.getcwd()
+        self.dispatched: list = []
+
+    def tearDown(self):
+        os.chdir(self._cwd)
+
+    def _session(self, wu, failure_note, cost_tracking=True):
+        self.dispatched.append(wu.wu_id)
+        write_stub_deliverable(wu)
+        return "```result\nstatus: complete\n```\n"
+
+    def run_loop(self, extra_patches=()) -> int:
+        with contextlib.ExitStack() as stack:
+            stack.enter_context(mock.patch.object(loop, "dispatch", self._session))
+            for target, name, repl in extra_patches:
+                stack.enter_context(mock.patch.object(target, name, repl))
+            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
+            return loop.run(None, dry_run=False, no_baseline_probe=True)
+
+    def events(self, fdir: Path, event_type: str) -> list:
+        return [e for e in _read_events(fdir / "events.jsonl")
+                if e["event_type"] == event_type]
+
+    def reasons(self, fdir: Path) -> list:
+        return [e["payload"].get("reason")
+                for e in self.events(fdir, "human_escalation")]
+
+    def assert_next_gate_untouched(self, fdir: Path, expected="draft"):
+        for name in NEXT_GATE_WUS:
+            self.assertEqual(_status(fdir / name), expected, name)
+
+
+class TestP1GateEntry(_Harness):
+
+    def test_enters_first_gate_not_passed_and_dispatches_only_there(self):
+        """P1 — fixture: write_armable_feature, gate 1 `passed` (T01 done),
+        gate 2 open and armed (units `pending`). The run enters gate 2, not
+        gate 1; gate 1 is untouched."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p1-enter", "review",
+                [(f"{FID}/T01", "implementation", "done")])
+            _set_status(fdir / "GATE-01.md", "passed")
+            for name in NEXT_GATE_WUS:
+                _set_status(fdir / name, "pending")
+            _commit_all(root, "gate 1 passed, gate 2 armed")
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 0)
+            self.assertEqual(self.dispatched,
+                             [f"{FID}/T{n:02d}" for n in range(11, 18)])
+            self.assertEqual(_status(fdir / "GATE-01.md"), "passed")
+            self.assertEqual(_status(fdir / "GATE-02.md"), "awaiting_review")
+
+    def test_all_gates_passed_dispatches_nothing_rc0(self):
+        """P1 — fixture: write_armable_feature with both gates `passed`,
+        every unit `done`. 'feature complete': rc 0, nothing dispatched, no
+        gate event."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p1-complete", "review",
+                [(f"{FID}/T01", "implementation", "done")])
+            _set_status(fdir / "GATE-01.md", "passed")
+            _set_status(fdir / "GATE-02.md", "passed")
+            for name in NEXT_GATE_WUS:
+                _set_status(fdir / name, "done")
+            _commit_all(root, "all passed")
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 0)
+            self.assertEqual(self.dispatched, [])
+            self.assertEqual(self.events(fdir, "gate_reached"), [])
+            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
+
+
+class TestP2Drafts(_Harness):
+
+    def test_entered_gate_with_draft_units_dispatches_nothing_rc2(self):
+        """P2 — fixture: write_armable_feature, gate 1 `passed`, gate 2 left
+        with its seven `draft` units. The run enters gate 2 and refuses."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p2-drafts", "review",
+                [(f"{FID}/T01", "implementation", "done")])
+            _set_status(fdir / "GATE-01.md", "passed")
+            _commit_all(root, "gate 1 passed")
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 2)
+            self.assertEqual(self.dispatched, [])
+            self.assert_next_gate_untouched(fdir, "draft")
+            self.assertEqual(_status(fdir / "GATE-02.md"), "open")
+            self.assertEqual(self.events(fdir, "gate_reached"), [])
+
+
+class TestP3HumanUnit(_Harness):
+
+    def test_human_unit_halts_without_spawning_a_session(self):
+        """P3 — fixture: write_armable_feature, gate 1 = [T01 `human`
+        pending, T02 implementation pending (depends on T01)]."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p3-human", "review",
+                [(f"{FID}/T01", "human", "pending"),
+                 (f"{FID}/T02", "implementation", "pending")])
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 1)
+            self.assertEqual(self.dispatched, [])
+            self.assertEqual(_status(fdir / "WU-T01.md"), "blocked_human")
+            self.assertEqual(_status(fdir / "WU-T02.md"), "pending")
+            self.assertEqual(_status(fdir / "GATE-01.md"), "open")
+            self.assertEqual(self.events(fdir, "gate_reached"), [])
+
+    def test_human_unit_after_done_units_dispatches_only_the_earlier_ones(self):
+        """P3 — fixture: write_armable_feature, gate 1 = [T01 implementation
+        pending, T02 `human` pending]. T01 runs; the human unit halts the run
+        before gate end."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p3-human-late", "review",
+                [(f"{FID}/T01", "implementation", "pending"),
+                 (f"{FID}/T02", "human", "pending")])
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 1)
+            self.assertEqual(self.dispatched, [f"{FID}/T01"])
+            self.assertEqual(_status(fdir / "WU-T01.md"), "done")
+            self.assertEqual(_status(fdir / "WU-T02.md"), "blocked_human")
+            self.assertEqual(_status(fdir / "GATE-01.md"), "open")
+
+
+class TestP4Budget(_Harness):
+
+    def test_spend_at_budget_before_next_unit_parks_gate_rc1(self):
+        """P4 — fixture: write_armable_feature, gate 1 `cost_budget_usd: 0`,
+        [T01 done, T02 pending], dial `auto`."""
+        with integration_workspace() as root:
+            os.chdir(root)
+            fdir = write_armable_feature(
+                root, FID, "p4-budget", "auto",
+                [(f"{FID}/T01", "implementation", "done"),
+                 (f"{FID}/T02", "implementation", "pending")],
+                gate1_gate_extra="cost_budget_usd: 0\n")
+
+            rc = self.run_loop()
+
+            self.assertEqual(rc, 1)
+            self.assertEqual(self.dispatched, [])
+            self.assertEqual(_status(fdir / "GATE-01.md"), "awaiting_review")
+            self.assertEqual(_status(fdir / "WU-T02.md"), "pending")
+            self.assertIn("gate_budget_exceeded", self.reasons(fdir))
+            self.assertEqual(self.events(fdir, "gate_reached"), [])
+            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
+            self.assert_next_gate_untouched(fdir, "draft")
+
+
+class TestP5BlockedHuman(_Harness):
+
+    def _fixture(self, root):
+        """T01 blocked_human, T02 depends on T01, T03 independent."""
+        fdir = write_armable_feature(
+            root, FID, "p5-blocked", "review",
+            [(f"{FID}/T01", "implementation", "blocked_human"),
+             (f"{FID}/T02", "implementation", "pending"),
+             (f"{FID}/T03", "implementation", "pending")])
+        plan = fdir / "PLAN.md"
+        plan.write_text(plan.read_text().replace(
+            f"depends_on: [{FID}/T02]", "depends_on: []"))
+        (fdir / "PLAN.baseline.json").unlink()
+        write_baseline_if_absent(fdir, load_plan_graph(
… (file truncated)

```
