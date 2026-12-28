### tests: PASS
```
$ python3 -m unittest tests.test_rearm_refusals -v -b
test_done_implementation_is_refused (tests.test_rearm_refusals.Refusals.test_done_implementation_is_refused) ... ok
test_empty_reason_is_refused (tests.test_rearm_refusals.Refusals.test_empty_reason_is_refused) ... ok
test_human_unit_is_refused (tests.test_rearm_refusals.Refusals.test_human_unit_is_refused) ... ok
test_pending_unit_is_refused (tests.test_rearm_refusals.Refusals.test_pending_unit_is_refused) ... ok
test_whitespace_reason_is_refused (tests.test_rearm_refusals.Refusals.test_whitespace_reason_is_refused) ... ok
test_flag_on_non_spinning_is_refused (tests.test_rearm_refusals.Spinning.test_flag_on_non_spinning_is_refused) ... ok
test_flags_exclusive (tests.test_rearm_refusals.Spinning.test_flags_exclusive) ... ok
test_no_flag_is_refused (tests.test_rearm_refusals.Spinning.test_no_flag_is_refused) ... ok
test_override (tests.test_rearm_refusals.Spinning.test_override) ... ok
test_reproduced (tests.test_rearm_refusals.Spinning.test_reproduced) ... ok

----------------------------------------------------------------------
Ran 12 tests in 2.109s

OK
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/tests-20261228T223051750553Z.log
```

### lint: PASS
```
$ ruff check specfuse .specfuse/scripts tests scripts
All checks passed!
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/lint-20261228T223051866733Z.log
```

### changelog-fragments: PASS
```
$ python3 -m specfuse.loop.changelog_fragments check
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/changelog-fragments-20261228T223051964811Z.log
```

### agent-policy-example-lint: PASS
```
$ python3 .specfuse/scripts/lint_agent_policy.py .specfuse/agent-policy.yml.example && python3 .specfuse/scripts/lint_agent_policy.py .specfuse/agent-policy.yml
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/agent-policy-example-lint-20261228T223052152811Z.log
```

### event-type-gate: PASS
```
$ python3 .specfuse/scripts/event_type_gate.py
ok: no validation errors across 110 events.jsonl file(s), 11477 event(s) checked
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/event-type-gate-20261228T223052852427Z.log
```

### roadmap-link-gate: PASS
```
$ python3 .specfuse/scripts/roadmap_link_gate.py
roadmap link lint: checked roadmap.md + roadmap-archive.md link graph — 0 error(s), 0 warning(s)
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/roadmap-link-gate-20261228T223052986585Z.log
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
evaluable=71 evaluated=71 could_not_evaluate=0 excluded_no_baseline=44
ok: 71 evaluable feature(s) swept clean, no not_evaluable verdicts
NO VERDICT FOUND: the gate command produced no recognisable pass/fail summary anywhere in its output — the lines above are the tail only, and may be unrelated to the failure. Run the command directly.
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/arm-sweep-gate-20261228T223054300845Z.log
```

### monitoring-example-lint: PASS
```
$ python3 .specfuse/scripts/lint_monitoring.py .specfuse/monitoring.yml.example
OK — monitoring config is structurally valid (or absent).
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/monitoring-example-lint-20261228T223054377734Z.log
```

### feature_oracle: FAIL
```
$ python3 -m unittest tests.test_rearm_oracle -v -b

======================================================================
FAIL: test_second_rearm_appends (tests.test_rearm_oracle.RearmEndToEnd.test_second_rearm_appends)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/christian/Specfuse/loop-feat-0264/tests/test_rearm_oracle.py", line 98, in test_second_rearm_appends
    self.assertEqual(r.returncode, 0, r.stderr)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2 != 0 : ERROR: FEAT-2099-0001/T01 has status done; only units with status blocked_human can be re-armed


----------------------------------------------------------------------
Ran 5 tests in 0.822s

FAILED (failures=1)
full output: .specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/work/gate-logs/feature_oracle-20261228T223055361970Z.log
```

## Rejected working-tree diff (discarded by git reset on block)

```diff
diff --git a/.specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/WU-02-refusals-and-dry-run.md b/.specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/WU-02-refusals-and-dry-run.md
index 4e416c56..3aec5148 100644
--- a/.specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/WU-02-refusals-and-dry-run.md
+++ b/.specfuse/features/FEAT-LOOP-2026-0264-specfuse-rearm/WU-02-refusals-and-dry-run.md
@@ -1,12 +1,17 @@
 ---
 id: FEAT-LOOP-2026-0264/T02
 type: implementation
-status: pending
-attempts: 0
+status: in_progress
+attempts: 1
 planned_cost_usd: 3.00
 produces:
   - specfuse/loop/rearm.py
   - tests/test_rearm_refusals.py
+model: sonnet
+effort: medium
+gate_set: code
+driver_version: 0.38.0
+started_at: 2026-12-28T22:30:01.026241+00:00
 ---
 
 # T02 — refusals, spinning attestation and `--dry-run`
diff --git a/specfuse/loop/rearm.py b/specfuse/loop/rearm.py
index a47cd55a..344d8f66 100644
--- a/specfuse/loop/rearm.py
+++ b/specfuse/loop/rearm.py
@@ -87,10 +87,45 @@ def _history_entry(fm: dict, reason: str, now: str) -> list[str]:
     ]
 
 
-def rearm(path: Path, reason: str, now: Optional[str] = None) -> None:
-    """Re-arm the unit file *path* with a single write."""
+SPINNING = "spinning_signature_repeat"
+_CLOSE_TYPES = ("close", "close-intermediate")
+
+
+def _refusal(fm: dict, wu_id: str, reason: str, reproduced: bool,
+             override: bool) -> Optional[str]:
+    """One plain-English refusal line, or None when the re-arm is allowed."""
+    if not reason.strip():
+        return "a re-arm needs a non-empty --reason (what changed since the block)"
+    wu_type = str(fm.get("type") or "implementation")
+    status = str(fm.get("status") or "")
+    if wu_type == "human":
+        return (f"{wu_id} is a type: human unit and is never re-armed; "
+                f"close it with `/unblock-wu {wu_id} --done --evidence \"...\"`")
+    allowed = ["blocked_human"] + (["done"] if wu_type in _CLOSE_TYPES else [])
+    if status not in allowed:
+        return (f"{wu_id} has status {status or '<none>'}; only units with "
+                f"status {' or '.join(allowed)} can be re-armed")
+    spinning = fm.get("escalation_reason") == SPINNING
+    if (reproduced or override) and not spinning:
+        return (f"{wu_id} was not escalated on {SPINNING}; "
+                f"--reproduced and --override do not apply")
+    if spinning and not (reproduced or override):
+        sig = fm.get("escalation_failure_signature") or "<unrecorded>"
+        return (f"{wu_id} escalated on {SPINNING} (signature: {sig}); reproduce "
+                f"the failure and pass --reproduced, or pass --override to bypass")
+    return None
+
+
+def _plan(path: Path, reason: str, now: Optional[str], reproduced: bool,
+          override: bool):
+    """(refusal, new_text, changes) for re-arming *path*; nothing is written."""
     fm, _body = loop.read_frontmatter(path)
-    lines = path.read_text().splitlines()
+    wu_id = str(fm.get("id") or path.stem)
+    refusal = _refusal(fm, wu_id, reason, reproduced, override)
+    if refusal:
+        return refusal, "", []
+    text = path.read_text()
+    lines = text.splitlines()
     j = 1
     while j < len(lines) and not loop.FM.match(lines[j]):
         j += 1
@@ -98,9 +133,23 @@ def rearm(path: Path, reason: str, now: Optional[str] = None) -> None:
     now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
     entry = _history_entry(fm, reason, now)
 
-    _set_scalar(block, "status", "pending")
-    _set_scalar(block, "attempts", 0)
-    _set_scalar(block, "re_arm_count", loop._int_or_zero(fm.get("re_arm_count")) + 1)
+    changes = []
+
+    def setter(key, value):
+        old = fm.get(key)
+        _set_scalar(block, key, value)
+        verb = "add" if old is None else "set"
+        changes.append(f"{verb} {key}: "
+                       f"{'' if old is None else f'{old} -> '}{value}")
+
+    setter("status", "pending")
+    setter("attempts", 0)
+    setter("re_arm_count", loop._int_or_zero(fm.get("re_arm_count")) + 1)
+    if reproduced:
+        setter("reproduced_signature",
+               str(fm.get("escalation_failure_signature") or ""))
+    if override:
+        setter("re_arm_override", "true")
 
     start = _top_level(block, "re_arm_history")
     if start is None:
@@ -119,8 +168,26 @@ def rearm(path: Path, reason: str, now: Optional[str] = None) -> None:
             # inline form (`re_arm_history: []`): replace with a block list
             block[start] = "re_arm_history:"
         block[end:end] = entry
+    changes.append("append re_arm_history entry:")
+    changes.extend(entry)
     new = ["---", *block, "---", *lines[j + 1:]]
-    path.write_text("\n".join(new) + "\n")
+    return None, "\n".join(new) + "\n", changes
+
+
+def rearm(path: Path, reason: str, now: Optional[str] = None,
+          reproduced: bool = False, override: bool = False,
+          dry_run: bool = False) -> list[str]:
+    """Re-arm the unit file *path* with a single write.
+
+    Raises ValueError (nothing written) when the re-arm is refused; returns
+    the planned changes, writing only when *dry_run* is false.
+    """
+    refusal, new_text, changes = _plan(path, reason, now, reproduced, override)
+    if refusal:
+        raise ValueError(refusal)
+    if not dry_run:
+        path.write_text(new_text)
+    return changes
 
 
 def main(argv: Optional[Sequence[str]] = None) -> int:
@@ -132,11 +199,26 @@ def main(argv: Optional[Sequence[str]] = None) -> int:
                     help="one-line re-arm rationale")
     ap.add_argument("--feature", default=None,
                     help="feature id or folder when WU_ID is a bare T-number")
+    group = ap.add_mutually_exclusive_group()
+    group.add_argument("--reproduced", action="store_true",
+                       help="attest the escalated spinning failure was reproduced")
+    group.add_argument("--override", action="store_true",
+                       help="bypass the spinning reproduction check explicitly")
+    ap.add_argument("--dry-run", action="store_true",
+                    help="print the planned write without making it")
     args = ap.parse_args(argv)
 
     feature_dir, ref = _resolve(args.wu_id, args.feature)
     path = feature_dir / ref["file"]
-    rearm(path, args.reason.strip())
+    try:
+        changes = rearm(path, args.reason.strip(), reproduced=args.reproduced,
+                        override=args.override, dry_run=args.dry_run)
+    except ValueError as exc:
+        print(f"ERROR: {exc}", file=sys.stderr)
+        return 2
+    if args.dry_run:
+        print("\n".join(changes))
+        return 0
     fm, _graph = loop.load_graph(feature_dir)
     feature_id = fm.get("feature_id") or feature_dir.name
     print(loop.resume_command_for(feature_id))
--- /dev/null
+++ b/tests/test_rearm_refusals.py
+#
+# Copyright 2026 Specfuse contributors
+# Licensed under the Apache License, Version 2.0. See LICENSE.
+#
+"""`rearm` refusals, spinning attestation and --dry-run."""
+
+from __future__ import annotations
+
+import unittest
+from types import SimpleNamespace
+
+from tests._loop_loader import load_loop
+from tests.test_rearm_oracle import BLOCKED, Base
+
+loop = load_loop()
+
+SIG = "pytest::test_x: AssertionError: a != b"
+SPIN = (
+    "---\nid: {fid}/T01\ntype: implementation\nstatus: blocked_human\n"
+    "attempts: 3\nescalation_reason: spinning_signature_repeat\n"
+    f"escalation_failure_signature: \"{SIG}\"\n---\n\n# T01\n"
+)
+
+
+def typed(text, wu_type=None, status=None):
+    if wu_type:
+        text = text.replace("type: implementation", f"type: {wu_type}")
+    if status:
+        text = text.replace("status: blocked_human", f"status: {status}")
+    return text
+
+
+class Refusals(Base):
+    def assertRefused(self, wu, text, *args, needle=None):
+        before = {p: p.read_bytes() for p in wu.parent.iterdir()}
+        r = self.run_rearm(f"{self.fid}/T01", *args)
+        self.assertEqual(r.returncode, 2, r.stderr)
+        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
+        if needle:
+            self.assertIn(needle, r.stderr)
+        self.assertEqual(before, {p: p.read_bytes() for p in wu.parent.iterdir()})
+
+    def test_empty_reason_is_refused(self):
+        wu = self.make(BLOCKED)
+        self.assertRefused(wu, BLOCKED, "--reason", "")
+
+    def test_whitespace_reason_is_refused(self):
+        wu = self.make(BLOCKED)
+        self.assertRefused(wu, BLOCKED, "--reason", "   ")
+
+    def test_human_unit_is_refused(self):
+        wu = self.make(typed(BLOCKED, "human"))
+        self.assertRefused(wu, BLOCKED, "--reason", "x",
+                           needle=f"/unblock-wu {self.fid}/T01 --done --evidence")
+
+    def test_pending_unit_is_refused(self):
+        wu = self.make(typed(BLOCKED, status="pending"))
+        self.assertRefused(wu, BLOCKED, "--reason", "x", needle="blocked_human")
+
+    def test_done_implementation_is_refused(self):
+        wu = self.make(typed(BLOCKED, status="done"))
+        self.assertRefused(wu, BLOCKED, "--reason", "x", needle="blocked_human")
+
+    def test_done_close_is_rearmed(self):
+        wu = self.make(typed(BLOCKED, "close", "done"))
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
+        self.assertEqual(r.returncode, 0, r.stderr)
+        self.assertEqual(loop.read_frontmatter(wu)[0]["status"], "pending")
+
+
+class Spinning(Base):
+    def gate(self, wu):
+        return loop.rearm_reproduction_gate(SimpleNamespace(file=wu))
+
+    def test_no_flag_is_refused(self):
+        wu = self.make(SPIN)
+        before = wu.read_bytes()
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
+        self.assertEqual(r.returncode, 2)
+        self.assertEqual(wu.read_bytes(), before)
+
+    def test_reproduced(self):
+        wu = self.make(SPIN)
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", "--reproduced")
+        self.assertEqual(r.returncode, 0, r.stderr)
+        fm, _ = loop.read_frontmatter(wu)
+        self.assertEqual(fm["reproduced_signature"], SIG)
+        self.assertEqual(self.gate(wu), (True, ""))
+
+    def test_override(self):
+        wu = self.make(SPIN)
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", "--override")
+        self.assertEqual(r.returncode, 0, r.stderr)
+        fm, _ = loop.read_frontmatter(wu)
+        self.assertIn(fm["re_arm_override"], (True, "true"))
+        self.assertEqual(self.gate(wu), (True, ""))
+
+    def test_flags_exclusive(self):
+        self.make(SPIN)
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x",
+                           "--reproduced", "--override")
+        self.assertNotEqual(r.returncode, 0)
+
+    def test_flag_on_non_spinning_is_refused(self):
+        for flag in ("--reproduced", "--override"):
+            wu = self.make(BLOCKED)
+            before = wu.read_bytes()
+            r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", flag)
+            self.assertEqual(r.returncode, 2, flag)
+            self.assertEqual(wu.read_bytes(), before)
+
+
+class DryRun(Base):
+    def test_dry_run_writes_nothing(self):
+        wu = self.make(BLOCKED)
+        before = {p: p.read_bytes() for p in wu.parent.iterdir()}
+        r = self.run_rearm(f"{self.fid}/T01", "--reason", "why not", "--dry-run")
+        self.assertEqual(r.returncode, 0, r.stderr)
+        for token in ("status", "attempts", "re_arm_count", "re_arm_history",
+                      "prior_status", "reason: why not"):
+            self.assertIn(token, r.stdout)
+        self.assertEqual(before, {p: p.read_bytes() for p in wu.parent.iterdir()})
+
+
+if __name__ == "__main__":
+    unittest.main()

```
