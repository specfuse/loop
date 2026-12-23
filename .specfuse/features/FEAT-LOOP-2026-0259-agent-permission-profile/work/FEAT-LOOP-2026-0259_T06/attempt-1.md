declared produces path(s) not in this WU's squash diff: specfuse/agent/driver_invoke.py

Two escape hatches: `produces_unchanged:` — the deliverable already holds at HEAD; `produces_amended:` — the plan named a path this solution did not need.

Each listed path is a deliverable this WU declared in `produces:` but did not change. Either make the declared change this attempt, or — if the deliverable already holds at HEAD — say so in the RESULT block under `produces_unchanged:` with the command and output that show it (result-contract.md, closing obligation 1). Do not declare done while a deliverable is untouched and unjustified.

```result
produces_unchanged:
  - path: specfuse/agent/driver_invoke.py
    justification: <the command you ran and its output showing the deliverable already holds>
produces_amended:
  - path: specfuse/agent/driver_invoke.py
    reason: <why this WU no longer needs this produces: path>
```

Refused before the verification gates: verification did not run.

Paths this attempt changed:
- `specfuse/loop/loop.py`
- `tests/test_session_profile_driver.py`

A deliverable guard refused this attempt before the verification gates ran. The previous attempt's edits are STILL PRESENT in the working tree but have NOT been verified. Keep what is correct, then do the missing deliverable work named above and re-emit the RESULT block in full. Make the declared `produces:` change this attempt, or justify it as already satisfied under `produces_unchanged:` in the RESULT block, before declaring done.

Retained diff (your tree is still here):

```diff
diff --git a/.specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/WU-06-driver-under-agent.md b/.specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/WU-06-driver-under-agent.md
index f0120f43..b4621e9c 100644
--- a/.specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/WU-06-driver-under-agent.md
+++ b/.specfuse/features/FEAT-LOOP-2026-0259-agent-permission-profile/WU-06-driver-under-agent.md
@@ -1,8 +1,8 @@
 ---
 id: FEAT-LOOP-2026-0259/T06
 type: implementation
-status: pending
-attempts: 0
+status: in_progress
+attempts: 1
 planned_cost_usd: 5.00
 produces_driver_helper:
   - dispatch
@@ -11,6 +11,11 @@ produces:
   - specfuse/loop/loop.py
   - specfuse/agent/driver_invoke.py
   - tests/test_session_profile_driver.py
+model: sonnet
+effort: medium
+gate_set: code
+driver_version: 0.37.2
+started_at: 2026-12-23T04:50:33.055642+00:00
 ---
 
 # T06 — the feature driver uses the profile when an agent run launched it
diff --git a/specfuse/loop/loop.py b/specfuse/loop/loop.py
index ee3f4b65..39970ed7 100644
--- a/specfuse/loop/loop.py
+++ b/specfuse/loop/loop.py
@@ -6606,6 +6606,14 @@ def dispatch(wu: WorkUnit, failure_note: str | None,
         # emitted in run()'s attempt loop; rationale lives in WU frontmatter.
         # Inserted after `-p` so it composes with --model/--effort/--output-format.
         cmd.insert(2, "--dangerously-skip-permissions")
+    # Agent-run profile (FEAT-LOOP-2026-0259/T06): empty unless the run's
+    # variables are set. An unsandboxed unit keeps its bypass flag, so the
+    # profile's --permission-mode pair is dropped to avoid a conflict.
+    profile_argv = session_profile.session_argv()
+    if profile_argv and wu.unsandboxed:
+        i = profile_argv.index("--permission-mode")
+        profile_argv = profile_argv[:i] + profile_argv[i + 2:]
+    cmd += profile_argv
     if cost_tracking:
         cmd += ["--output-format", "json"]
     # Same reasoning as the gate runner: a dispatched agent runs the project's
@@ -12827,7 +12835,8 @@ def build_judge_cmd() -> list[str]:
     """
     cmd = [p.replace("{model}", JUDGE_MODEL).replace("{effort}", JUDGE_EFFORT)
            for p in CLAUDE_CMD]
-    return resolve_claude_cmd(cmd) + ["--output-format", "json"]
+    return (resolve_claude_cmd(cmd) + session_profile.session_argv()
+            + ["--output-format", "json"])
 
 
 def run_judge_session(
--- /dev/null
+++ b/tests/test_session_profile_driver.py
+# Copyright 2026 Specfuse contributors
+# Licensed under the Apache License, Version 2.0. See LICENSE.
+"""The feature driver uses the agent run's profile (FEAT-LOOP-2026-0259/T06)."""
+
+from __future__ import annotations
+
+import json
+import sys
+import unittest
+from pathlib import Path
+from unittest import mock
+
+from tests._loop_loader import REPO_ROOT, load_loop
+
+if str(REPO_ROOT) not in sys.path:
+    sys.path.insert(0, str(REPO_ROOT))
+
+from specfuse.agent import driver_invoke
+from specfuse.loop import session_profile as sp
+
+loop = load_loop()
+
+_PROFILE = sp.SessionProfile(
+    mode="dontAsk", settings={"permissions": {"allow": ["Bash(ls:*)"]}})
+
+
+def _wu(unsandboxed=False):
+    return loop.WorkUnit(
+        wu_id="FEAT-2026-9999/T01", file=Path("WU-T01.md"), depends_on=[],
+        type="implementation", model="claude-sonnet-4-6", effort="medium",
+        status="pending", attempts=0, title="t", body="body",
+        unsandboxed=unsandboxed,
+        unsandboxed_rationale="r" if unsandboxed else "",
+    )
+
+
+def _dispatch_argv(wu, stdout="ignored"):
+    proc = mock.MagicMock(stdout=stdout, returncode=0)
+    with mock.patch.object(loop.subprocess, "run", return_value=proc) as run:
+        loop.dispatch(wu, None, cost_tracking=False, dispatch_skills=True)
+    return run.call_args[0][0]
+
+
+class DispatchArgvTest(unittest.TestCase):
+    def test_profile_flags_present_when_active(self):
+        with sp.activated(_PROFILE):
+            cmd = _dispatch_argv(_wu())
+        i = cmd.index("--permission-mode")
+        self.assertEqual(cmd[i + 1], "dontAsk")
+        j = cmd.index("--setting-sources")
+        self.assertEqual(cmd[j + 1], "project")
+        self.assertIn("--settings", cmd)
+
+    def test_unchanged_when_unset(self):
+        cmd = _dispatch_argv(_wu())
+        for flag in ("--permission-mode", "--setting-sources", "--settings"):
+            self.assertNotIn(flag, cmd)
+
+
+class JudgeArgvTest(unittest.TestCase):
+    def test_profile_flags_present_when_active(self):
+        with sp.activated(_PROFILE):
+            cmd = loop.build_judge_cmd()
+        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "dontAsk")
+        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
+        self.assertIn("--settings", cmd)
+
+    def test_unchanged_when_unset(self):
+        cmd = loop.build_judge_cmd()
+        for flag in ("--permission-mode", "--setting-sources", "--settings"):
+            self.assertNotIn(flag, cmd)
+        self.assertEqual(cmd[-2:], ["--output-format", "json"])
+
+
+class UnsandboxedUnitTest(unittest.TestCase):
+    def test_bypass_kept_and_permission_mode_dropped(self):
+        with sp.activated(_PROFILE):
+            cmd = _dispatch_argv(_wu(unsandboxed=True))
+        self.assertIn("--dangerously-skip-permissions", cmd)
+        self.assertNotIn("--permission-mode", cmd)
+        self.assertNotIn("dontAsk", cmd)
+        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
+        self.assertIn("--settings", cmd)
+
+
+class DriverInvokeEnvTest(unittest.TestCase):
+    def test_runner_subprocess_inherits_both_variables(self):
+        runner = driver_invoke.teeing_runner(None)
+        code = ("import os;print(os.environ.get(%r),"
+                "bool(os.environ.get(%r)))" % (sp.MODE_ENV, sp.SETTINGS_ENV))
+        with sp.activated(_PROFILE):
+            result = runner([sys.executable, "-c", code])
+        self.assertEqual(result.stdout.strip(), "dontAsk True")
+
+
+class DenialsReachEventsTest(unittest.TestCase):
+    def test_denied_bash_curl_in_attempt_usage(self):
+        envelope = json.dumps({
+            "result": "ok", "total_cost_usd": 0.1,
+            "usage": {"input_tokens": 1, "output_tokens": 2},
+            "permission_denials": [{
+                "tool_name": "Bash", "tool_use_id": "t1",
+                "tool_input": {"command": "curl -s https://x"}}],
+        })
+        with sp.activated(_PROFILE):
+            proc = mock.MagicMock(stdout=envelope, returncode=0)
+            with mock.patch.object(loop.subprocess, "run", return_value=proc):
+                _, usage = loop.dispatch(_wu(), None, dispatch_skills=True)
+        self.assertIn("Bash(curl)", usage["permission_denials"])
+
+
+if __name__ == "__main__":
+    unittest.main()

```
