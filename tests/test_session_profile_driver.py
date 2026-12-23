# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The feature driver uses the agent run's profile (FEAT-LOOP-2026-0259/T06)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import REPO_ROOT, load_loop

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent import driver_invoke
from specfuse.loop import session_profile as sp

loop = load_loop()

_PROFILE = sp.SessionProfile(
    mode="dontAsk", settings={"permissions": {"allow": ["Bash(ls:*)"]}})


def _wu(unsandboxed=False):
    return loop.WorkUnit(
        wu_id="FEAT-2026-9999/T01", file=Path("WU-T01.md"), depends_on=[],
        type="implementation", model="claude-sonnet-4-6", effort="medium",
        status="pending", attempts=0, title="t", body="body",
        unsandboxed=unsandboxed,
        unsandboxed_rationale="r" if unsandboxed else "",
    )


def _dispatch_argv(wu, stdout="ignored"):
    proc = mock.MagicMock(stdout=stdout, returncode=0)
    with mock.patch.object(loop.subprocess, "run", return_value=proc) as run:
        loop.dispatch(wu, None, cost_tracking=False, dispatch_skills=True)
    return run.call_args[0][0]


class DispatchArgvTest(unittest.TestCase):
    def test_profile_flags_present_when_active(self):
        with sp.activated(_PROFILE):
            cmd = _dispatch_argv(_wu())
        i = cmd.index("--permission-mode")
        self.assertEqual(cmd[i + 1], "dontAsk")
        j = cmd.index("--setting-sources")
        self.assertEqual(cmd[j + 1], "project")
        self.assertIn("--settings", cmd)

    def test_unchanged_when_unset(self):
        cmd = _dispatch_argv(_wu())
        for flag in ("--permission-mode", "--setting-sources", "--settings"):
            self.assertNotIn(flag, cmd)


class JudgeArgvTest(unittest.TestCase):
    def test_profile_flags_present_when_active(self):
        with sp.activated(_PROFILE):
            cmd = loop.build_judge_cmd()
        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
        self.assertIn("--settings", cmd)

    def test_unchanged_when_unset(self):
        cmd = loop.build_judge_cmd()
        for flag in ("--permission-mode", "--setting-sources", "--settings"):
            self.assertNotIn(flag, cmd)
        self.assertEqual(cmd[-2:], ["--output-format", "json"])


class UnsandboxedUnitTest(unittest.TestCase):
    def test_bypass_kept_and_permission_mode_dropped(self):
        with sp.activated(_PROFILE):
            cmd = _dispatch_argv(_wu(unsandboxed=True))
        self.assertIn("--dangerously-skip-permissions", cmd)
        self.assertNotIn("--permission-mode", cmd)
        self.assertNotIn("dontAsk", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
        self.assertIn("--settings", cmd)


class DriverInvokeEnvTest(unittest.TestCase):
    def test_runner_subprocess_inherits_both_variables(self):
        runner = driver_invoke.teeing_runner(None)
        code = ("import os;print(os.environ.get(%r),"
                "bool(os.environ.get(%r)))" % (sp.MODE_ENV, sp.SETTINGS_ENV))
        with sp.activated(_PROFILE):
            result = runner([sys.executable, "-c", code])
        self.assertEqual(result.stdout.strip(), "dontAsk True")


class DenialsReachEventsTest(unittest.TestCase):
    def test_denied_bash_curl_in_attempt_usage(self):
        envelope = json.dumps({
            "result": "ok", "total_cost_usd": 0.1,
            "usage": {"input_tokens": 1, "output_tokens": 2},
            "permission_denials": [{
                "tool_name": "Bash", "tool_use_id": "t1",
                "tool_input": {"command": "curl -s https://x"}}],
        })
        with sp.activated(_PROFILE):
            proc = mock.MagicMock(stdout=envelope, returncode=0)
            with mock.patch.object(loop.subprocess, "run", return_value=proc):
                _, usage = loop.dispatch(_wu(), None, dispatch_skills=True)
        self.assertIn("Bash(curl)", usage["permission_denials"])

    def test_denials_reach_the_attempt_outcome_event(self):
        # #3817/#3818: assert on the event the driver writes, not only on
        # dispatch()'s return value.
        envelope = json.dumps({
            "result": "ok", "total_cost_usd": 0.1,
            "usage": {"input_tokens": 1, "output_tokens": 2},
            "permission_denials": [{
                "tool_name": "Bash", "tool_use_id": "t1",
                "tool_input": {"command": "curl -s https://x"}}],
        })
        wu = _wu()
        with sp.activated(_PROFILE):
            proc = mock.MagicMock(stdout=envelope, returncode=0)
            with mock.patch.object(loop.subprocess, "run", return_value=proc):
                _, usage = loop.dispatch(wu, None, dispatch_skills=True)
        attempt_record = {"duration_seconds": 1.0}
        attempt_record.update(usage)
        event = loop.emit_attempt_outcome(wu, 1, "passed", attempt_record)
        self.assertEqual(event["event_type"], "attempt_outcome")
        self.assertIn("Bash(curl)", event["payload"]["permission_denials"])

    def test_no_denials_key_without_a_profile(self):
        event = loop.emit_attempt_outcome(_wu(), 1, "passed", {"cost_usd": 0.1})
        self.assertNotIn("permission_denials", event["payload"])


if __name__ == "__main__":
    unittest.main()
