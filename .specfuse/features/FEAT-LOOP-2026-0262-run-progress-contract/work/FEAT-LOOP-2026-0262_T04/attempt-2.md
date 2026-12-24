### tests: PASS
```
$ python3 -m unittest tests.test_halt_decisions_pinned -v -b
test_clean_predicate_arms_next_gate_and_dispatches_nothing_more (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_clean_predicate_arms_next_gate_and_dispatches_nothing_more)
P7 positive — fixture: write_armable_feature, dial `auto`, gate 1 ... ok
test_dispatching_last_unit_then_arming_stops_before_next_gate (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_dispatching_last_unit_then_arming_stops_before_next_gate)
P7 — fixture: write_armable_feature, dial `auto`, gate 1 = [T01 ... ok
test_judge_editing_hit_arms_nothing (tests.test_halt_decisions_pinned.TestP7GateEndAuto.test_judge_editing_hit_arms_nothing)
P7 negative control — same fixture as the clean test, predicate ... ok
test_rerun_on_awaiting_review_gate_with_all_units_done (tests.test_halt_decisions_pinned.TestP8TerminalAndRerun.test_rerun_on_awaiting_review_gate_with_all_units_done)
P8 — fixture: write_armable_feature, dial `review`, gate 1 ... ok
test_terminal_gate_end_parks_awaiting_review_rc0_no_arm (tests.test_halt_decisions_pinned.TestP8TerminalAndRerun.test_terminal_gate_end_parks_awaiting_review_rc0_no_arm)
P8 — fixture: write_armable_feature, dial `auto`, gate 1 `passed`, ... ok

----------------------------------------------------------------------
Ran 14 tests in 10.518s

OK
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/tests-20261224T211626518399Z.log
```

### lint: PASS
```
$ ruff check specfuse .specfuse/scripts tests scripts
All checks passed!
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/lint-20261224T211626577051Z.log
```

### changelog-fragments: PASS
```
$ python3 -m specfuse.loop.changelog_fragments check
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/changelog-fragments-20261224T211626650404Z.log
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
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/agent-policy-example-lint-20261224T211626783436Z.log
```

### event-type-gate: PASS
```
$ python3 .specfuse/scripts/event_type_gate.py
ok: no validation errors across 103 events.jsonl file(s), 9189 event(s) checked
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/event-type-gate-20261224T211627284204Z.log
```

### roadmap-link-gate: PASS
```
$ python3 .specfuse/scripts/roadmap_link_gate.py
roadmap link lint: checked roadmap.md + roadmap-archive.md link graph — 0 error(s), 0 warning(s)
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/roadmap-link-gate-20261224T211627351629Z.log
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
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/arm-sweep-gate-20261224T211628223920Z.log
```

### monitoring-example-lint: PASS
```
$ python3 .specfuse/scripts/lint_monitoring.py .specfuse/monitoring.yml.example
OK — monitoring config is structurally valid (or absent).
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/monitoring-example-lint-20261224T211628294966Z.log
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
Ran 36 tests in 29.077s

FAILED (errors=1)
full output: .specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/work/gate-logs/feature_oracle-20261224T211657615198Z.log
```

## Rejected working-tree diff (discarded by git reset on block)

```diff
diff --git a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02.md b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02.md
index 08ff18d1..696f66bf 100644
--- a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02.md
+++ b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/GATE-02.md
@@ -3,6 +3,13 @@ gate: 2
 status: open
 feature_oracle: "python3 -m unittest tests.test_halt_decisions_pinned tests.test_status_plan_contract tests.test_status_contract -v -b"
 cost_budget_usd: 31.00
+baseline:
+  sha: faa14d09f54820f893caa47bf44c6bacd3b419ce
+  probed_at: 2026-12-24T20:54:33.063415+00:00
+  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:6b997cd72fde79fcac53bf3bb3deb90daab1b378:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:8cf0efb4b75b4b504034e4790233e7aa99087b05:9364831e117241098b870cf05b9ed93204fa35c3:b18a2a46fbba7facf6d64c25a26ec0f6fb92104f:bbd1aea514612d76722a18c7aece7c767cf1a076:bed00865d10de5d5490f75aa2df936df055fb62c:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
+  entry_sha: faa14d09f54820f893caa47bf44c6bacd3b419ce
+  source: attributed:FEAT-LOOP-2026-0262/T04
+  failing: []
 ---
 
 # Gate 2 — STATUS.json carries the plan, the next stop point and an ETA
diff --git a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
index cd972de8..362f08e6 100644
--- a/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
+++ b/.specfuse/features/FEAT-LOOP-2026-0262-run-progress-contract/WU-04-pin-stop-and-arm-decisions.md
@@ -2,7 +2,7 @@
 id: FEAT-LOOP-2026-0262/T04
 type: implementation
 status: pending
-attempts: 0
+attempts: 2
 planned_cost_usd: 3.00
 produces:
   - tests/test_halt_decisions_pinned.py
--- /dev/null
+++ b/tests/test_halt_decisions_pinned.py
+#
+# Copyright 2026 Specfuse contributors
+# Licensed under the Apache License, Version 2.0. See LICENSE.
+#
+"""FEAT-LOOP-2026-0262/T04 — characterization of today's stop and arm decisions.
+
+One `specfuse run` process runs one gate and returns. Each test drives
+`loop.run()` through a stubbed agent session and pins what the driver does
+today: return code, units dispatched (in order), gate and unit statuses on
+disk, and event types. Nothing here asserts what the code "should" do; T05's
+extraction must keep every test green without edits.
+
+Pins P1-P8 are named in each test's docstring together with its fixture.
+"""
+
+from __future__ import annotations
+
+import contextlib
+import io
+import json
+import os
+import re
+import subprocess
+import unittest
+from pathlib import Path
+from unittest import mock
+
+from specfuse.loop.arm_eval import ArmDecision, ClassVerdict
+from specfuse.loop.plan_baseline import load_plan_graph, write_baseline_if_absent
+
+from tests._loop_loader import load_loop
+from tests._workspace import integration_workspace, write_stub_deliverable
+from tests.test_arm_wiring import write_armable_feature
+
+loop = load_loop()
+
+FID = "FEAT-2026-9100"
+SLUG = "pinned"
+GATE2 = [f"{FID}/T{n:02d}" for n in range(11, 18)]
+
+
+def _fm_status(path: Path) -> str:
+    m = re.search(r"^status: (.*)$", path.read_text(), flags=re.MULTILINE)
+    return m.group(1).strip() if m else ""
+
+
+def _read_events(fdir: Path) -> list:
+    p = fdir / "events.jsonl"
+    if not p.exists():
+        return []
+    return [json.loads(ln) for ln in p.read_text().splitlines() if ln]
+
+
+def _commit(root: Path, msg: str = "fixture edit") -> None:
+    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
+    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", msg,
+                    "--allow-empty"], check=True)
+
+
+def _sub(path: Path, pattern: str, repl: str) -> None:
+    text, n = re.subn(pattern, repl, path.read_text(), count=1,
+                      flags=re.MULTILINE)
+    assert n == 1, (path, pattern)
+    path.write_text(text)
+
+
+def _set_wu(fdir: Path, wu_id: str, status: str) -> None:
+    _sub(fdir / f"WU-{wu_id.split('/')[-1]}.md", r"^status: .*$",
+         f"status: {status}")
+
+
+def _set_type(fdir: Path, wu_id: str, wu_type: str) -> None:
+    _sub(fdir / f"WU-{wu_id.split('/')[-1]}.md", r"^type: .*$",
+         f"type: {wu_type}")
+
+
+def _set_gate(fdir: Path, number: int, status: str) -> None:
+    _sub(fdir / f"GATE-{number:02d}.md", r"^status: .*$", f"status: {status}")
+
+
+def _rebaseline(fdir: Path) -> None:
+    (fdir / "PLAN.baseline.json").unlink(missing_ok=True)
+    write_baseline_if_absent(fdir, load_plan_graph(fdir))
+
+
+def _decision(fired: "str | None") -> "callable":
+    """Arm-predicate stub: all classes clean, except `fired` (if given)."""
+    def stub(feature_dir, just_closed_gate):
+        classes = {
+            name: ClassVerdict("clean", "n/a")
+            for name in ("budget_projection", "judge_editing",
+                         "decision_class_paths", "retroactive_edits",
+                         "drift_caps", "missing_provenance",
+                         "open_questions_human_only")
+        }
+        if fired:
+            classes[fired] = ClassVerdict("fired", "PIN_TEST_HIT")
+        return ArmDecision(
+            would_arm=fired is None, classes=classes, feature_id=FID,
+            gate_id=just_closed_gate, predicate_version="v1")
+    return stub
+
+
+class _Run:
+    """One `loop.run()` against a fixture; records what it observed."""
+
+    def __init__(self, root: Path, fdir: Path, units_of_gate_1: list,
+                 *, patches: "dict | None" = None):
+        self.root, self.fdir = root, fdir
+        self.dispatched: list = []
+
+        def session(wu, failure_note, cost_tracking=True):
+            self.dispatched.append(wu.wu_id)
+            write_stub_deliverable(wu)
+            return "```result\nstatus: complete\n```\n"
+
+        cwd = os.getcwd()
+        os.chdir(root)
+        try:
+            with contextlib.ExitStack() as stack:
+                stack.enter_context(mock.patch.object(loop, "dispatch", session))
+                for name, repl in (patches or {}).items():
+                    stack.enter_context(mock.patch.object(loop, name, repl))
+                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
+                self.rc = loop.run(None, dry_run=False, no_baseline_probe=True)
+        finally:
+            os.chdir(cwd)
+        self.events = _read_events(fdir)
+        self.types = [e["event_type"] for e in self.events]
+
+    def gate(self, n: int) -> str:
+        return _fm_status(self.fdir / f"GATE-{n:02d}.md")
+
+    def wu(self, wu_id: str) -> str:
+        return _fm_status(self.fdir / f"WU-{wu_id.split('/')[-1]}.md")
+
+    def reasons(self) -> list:
+        return [e["payload"].get("reason") for e in self.events
+                if e["event_type"] == "human_escalation"]
+
+
+def _gate1(*specs) -> list:
+    return [(f"{FID}/T{n:02d}", "implementation", st) for n, st in specs]
+
+
+class _Base(unittest.TestCase):
+    def setUp(self):
+        self._cwd = os.getcwd()
+
+    def tearDown(self):
+        os.chdir(self._cwd)
+
+    def feature(self, root, autonomy, units, **kw):
+        os.chdir(root)
+        return write_armable_feature(root, FID, SLUG, autonomy, units, **kw)
+
+    def drop_autonomy(self, root, fdir):
+        _sub(fdir / "PLAN.md", r"^autonomy_default: .*\n", "")
+        _commit(root, "drop dial")
+
+
+class TestP1GateEntered(_Base):
+    def test_first_not_passed_gate_is_entered(self):
+        """P1 — fixture: write_armable_feature, dial `review`, gate 1
+        `passed`, gate 2 units `pending`. Run enters gate 2, not gate 1."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "review", _gate1((1, "done")))
+            _set_gate(fdir, 1, "passed")
+            for w in GATE2:
+                _set_wu(fdir, w, "pending")
+            _commit(root)
+            r = _Run(root, fdir, [])
+            self.assertEqual(r.dispatched, GATE2)
+            self.assertEqual(r.rc, 0)
+
+    def test_every_gate_passed_is_feature_complete_nothing_dispatched(self):
+        """P1 — fixture: write_armable_feature, both gates `passed`, every
+        unit `done`. Nothing dispatched, rc 0."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "review", _gate1((1, "done")))
+            _set_gate(fdir, 1, "passed")
+            _set_gate(fdir, 2, "passed")
+            for w in GATE2:
+                _set_wu(fdir, w, "done")
+            _commit(root)
+            r = _Run(root, fdir, [])
+            self.assertEqual(r.dispatched, [])
+            self.assertEqual(r.rc, 0)
+            self.assertNotIn("human_escalation", r.types)
+
+
+class TestP2DraftUnits(_Base):
+    def test_entered_gate_with_draft_units_dispatches_nothing_rc2(self):
+        """P2 — fixture: write_armable_feature, gate 1 holds T01 `draft`.
+        Nothing dispatched, rc 2, unit stays `draft`."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "review", _gate1((1, "draft")))
+            r = _Run(root, fdir, [])
+            self.assertEqual(r.dispatched, [])
+            self.assertEqual(r.rc, 2)
+            self.assertEqual(r.wu(f"{FID}/T01"), "draft")
+
+
+class TestP3HumanUnit(_Base):
+    def test_human_unit_halts_without_spawning_a_session(self):
+        """P3 — fixture: write_armable_feature, gate 1 = [T01 `human` pending,
+        T02 pending]. No session spawned; T01 goes `blocked_human`."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "review",
+                                _gate1((1, "pending"), (2, "pending")))
+            _set_type(fdir, f"{FID}/T01", "human")
+            _commit(root)
+            r = _Run(root, fdir, [])
+            self.assertEqual(r.dispatched, [])
+            self.assertEqual(r.wu(f"{FID}/T01"), "blocked_human")
+            self.assertEqual(r.wu(f"{FID}/T02"), "pending")
+            self.assertEqual(r.gate(1), "open")
+            self.assertIn("human_escalation", r.types)
+            self.assertNotIn("gate_reached", r.types)
+            self.assertEqual(r.rc, 1)
+
+
+class TestP4Budget(_Base):
+    def test_spent_budget_parks_gate_awaiting_review_rc1(self):
+        """P4 — fixture: write_armable_feature, dial `auto`, gate 1 =
+        [T01 done, T02 pending], `cost_budget_usd: 0`. Next unit not
+        dispatched; gate `awaiting_review`; `gate_budget_exceeded`; rc 1."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "auto",
+                                _gate1((1, "done"), (2, "pending")),
+                                gate1_gate_extra="cost_budget_usd: 0\n")
+            r = _Run(root, fdir, [])
+            self.assertEqual(r.dispatched, [])
+            self.assertEqual(r.rc, 1)
+            self.assertEqual(r.gate(1), "awaiting_review")
+            self.assertEqual(r.reasons(), ["gate_budget_exceeded"])
+            self.assertEqual(r.wu(GATE2[0]), "draft")
+            self.assertNotIn("gate_auto_armed", r.types)
+
+
+class TestP5BlockedHuman(_Base):
+    def test_blocked_unit_leaves_independent_units_dispatched(self):
+        """P5 — fixture: write_armable_feature, gate 1 = [T01 `blocked_human`,
+        T02 pending depends on T01, T03 pending with no deps]. T03 runs; T02
+        does not; gate does not close."""
+        with integration_workspace() as root:
+            fdir = self.feature(root, "review", _gate1(
+                (1, "blocked_human"), (2, "pending"), (3, "pending")))
+            _sub(fdir / "PLAN.md",
+                 rf"(id: {FID}/T03\n\s+file: WU-T03.md\n\s+depends_on: )\[.*\]",
+                 r"\1[]")
+            _rebaseline(fdir)
+     
… (file truncated)

```
